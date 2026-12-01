"""Check fixed-input Actor and grader receipts and report paired native outcomes."""
from collections import Counter, defaultdict
import json
from statistics import median

from actor_contract_trial import ALIAS, ARMS, EXT, HERE, PRIVATE, QWEN_WIDE, RUN, read
from qamc.common import sha
from qamc_rpeval_terminal_judge_sensitivity import inspect, pair_bounds
from rpe_score_sensitivity import replies, score_wire_index
from summarize_extension import RPE_METRICS, common, compare


REFERENCE = "ARCHIVED_IPE_FIGURE17"
EXTERNAL = {"ARCHIVED_MEMGATE_FIGURE17": "MEMGATE", "ARCHIVED_FULL_FIGURE17": "FULL"}
REFERENCES = {REFERENCE: "NATIVE", **EXTERNAL}
PAIRS = (("G_FIGURE", "G_COMMON"), ("G_FIGURE", "G_SHORT"), ("G_SHORT", "G_COMMON"),
         ("I_FIGURE", "I_COMMON"), ("G_FIGURE", "I_FIGURE"), ("G_FIGURE", REFERENCE),
         ("G_COMMON", REFERENCE), ("G_SHORT", REFERENCE), ("I_COMMON", REFERENCE),
         ("I_FIGURE", REFERENCE), *(("G_FIGURE", arm) for arm in EXTERNAL))


def score_cell(uid, arm, row, wide, positions, track):
    if arm in REFERENCES:
        saved = wide[uid]["arms"][REFERENCES[arm]]
    else:
        saved = {"scores": row.get("scores", {})}
    if track not in saved["scores"]:
        return None
    value = RPE_METRICS["score"]({"arms": {arm: saved}, "positions": positions}, arm, track)
    return ({"primary": value["matched"], "positions": positions,
             "full_match": int(value["exact"]), **value["metrics"]} if value else None)


def sections(cards):
    grouped = defaultdict(list)
    for uid, card in cards.items():
        row = {"uid": uid, **card}
        grouped["all"].append(row)
        grouped["stratum/" + card["stratum"]].append(row)
        grouped["route_history/" + ("visible" if card["general_history_count"] else "empty")].append(row)
        grouped["route_influence/" + ("labeled" if card["general_label_count"] else "unlabeled")].append(row)
        grouped["parent/" + card["parent"]].append(row)
    return grouped


def contrast(rows, cells):
    four = ("G_COMMON", "G_FIGURE", "I_COMMON", "I_FIGURE")
    cohort = common(rows, cells, four)
    result = []
    for card in rows:
        vals = [cells.get((card["uid"], arm)) for arm in four]
        if all(vals):
            a, b, c, d = [x["primary"] for x in vals]
            result.append((b - a) - (d - c))
    return {**cohort, "interaction_match": sum(result), "interaction_task_values": result}


def sensitivity(cards, attempts, pinned):
    labels = {r["uid"]: r["labels"] for r in read(
        HERE.parent / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"] if r["uid"] in cards}
    original = score_wire_index(QWEN_WIDE, "NATIVE")
    source = {REFERENCE: replies(QWEN_WIDE, pinned["service"]), "fresh": replies(RUN, pinned["service"])}
    result, flags, evaluated = {}, defaultdict(Counter), {}
    track = "DetailedJudge"
    for uid, c in cards.items():
        if uid not in labels:
            continue
        for arm in (*ARMS, REFERENCE):
            answer = c["native_answer"] if arm == REFERENCE else attempts[uid, arm].get("answer")
            if not answer:
                continue
            wire = {**EXT.RPE_HELP["DATA"].judge_wire_for(c["score_frames"][track], answer), "model": ALIAS}
            digest = sha(wire)
            if arm == REFERENCE and original[uid, "NATIVE"] != digest:
                raise ValueError("The reference score is not paired to this task and answer")
            receipt = source[REFERENCE if arm == REFERENCE else "fresh"].get(digest)
            if not receipt or receipt["status"] != "OK":
                continue
            score = EXT.RPE_HELP["CROSS"]["score"](receipt, c["positions"], track)
            if not score.get("match"):
                continue
            verdict = inspect({"uid": uid, "method": arm, "answer": answer, "native_fields": score,
                               "raw_scores": {"RPEvalJudge": receipt["answer"]}}, labels[uid])
            flags[arm].update(verdict["flags"])
            evaluated[uid, arm] = verdict
    for a, b in (p for p in PAIRS if p[1] not in EXTERNAL):
        totals = Counter()
        for uid in cards:
            x, y = (evaluated.get((uid, arm)) for arm in (a, b))
            if x is None or y is None:
                continue
            low, high = pair_bounds(x, y)
            totals.update(paired=1, positions=x["positions"], min_delta=low, max_delta=high)
            if not (x["flags"] or y["flags"]):
                totals.update(unflagged_pairs=1, unflagged_positions=x["positions"],
                              treatment=x["matched"], comparison=y["matched"])
        result[f"{a}_vs_{b}"] = totals
    return {"paired_bounds": result, "flags": flags, "labeled_tasks": len(labels)}


def main():
    pin, result = (read(PRIVATE / f"{name}.json") for name in ("FROZEN", "SETTLED"))
    cards = pin["cards"]
    rows = {(r["uid"], r["method"]): r for r in result["rows"]}
    if (len(rows) != len(result["rows"]) or set(rows) != {(uid, arm) for uid in cards for arm in ARMS}):
        raise ValueError("Allocation and settled Actor rows differ")
    lengths = defaultdict(list)
    for (uid, arm), row in rows.items():
        original = cards[uid]["general_wire_sha256"] if arm == "G_COMMON" else sha(cards[uid]["jobs"][arm])
        if row["actor_request_sha256"] != original:
            raise ValueError("Unverified writer input")
        if row["actor_status"] == "OK":
            if sha(row["answer"]) != row["answer_sha256"]:
                raise ValueError("Unverified Actor output")
            lengths[arm].append(len(row["answer"]))
    wide = {r["uid"]: r for r in read(QWEN_WIDE / "private/SETTLED.json")["rows"]}
    results = {}
    caps = {uid: c["positions"] for uid, c in cards.items()}
    for track in EXT.RPE_HELP["TRACKS"]:
        cells = {(uid, arm): score_cell(uid, arm, rows.get((uid, arm)), wide, caps[uid], track)
                 for uid in cards for arm in (*ARMS, *REFERENCES)}
        results[track] = {
            group: {"common": common(panel, cells, (*ARMS, REFERENCE)),
                    "external_common": common(panel, cells, ("G_FIGURE", *REFERENCES)),
                    "crossover": contrast(panel, cells),
                    "pairs": {f"{a}_vs_{b}": compare(panel, cells, caps, a, b) for a, b in PAIRS}}
            for group, panel in sections(cards).items()}
    cost = {}
    for stage in pin["limits"]:
        receipts = [read(p) for p in (RUN / stage / "visible").glob("*/record.json")]
        if any(r["status"] == "OK" and r.get("returned_models") != [ALIAS] for r in receipts):
            raise ValueError("Service returned an unexpected alias")
        usage = [(r.get("usage") or {}).get("total_tokens") for r in receipts]
        elapsed = [r["elapsed_seconds"] for r in receipts if isinstance(r.get("elapsed_seconds"), (int, float))]
        cost[stage] = {"outcomes": Counter(r["status"] for r in receipts),
                       "reported_tokens": sum(i for i in usage if i is not None),
                       "usage_unknown": usage.count(None), "median_seconds": median(elapsed) if elapsed else None,
                       "automatic_retries": sum(r.get("automatic_retries", 0) for r in receipts)}
    print(json.dumps({"panels": results, "detailed_sensitivity": sensitivity(cards, rows, pin),
                      "cost": cost, "dispatch": result["dispatch"], "median_answer_characters": {
                          arm: median(values) for arm, values in lengths.items()}}, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
