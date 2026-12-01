"""Aggregate settled wide-panel assignments without including tasks from another stage."""
import argparse
from collections import Counter, defaultdict
import json
from random import Random
from statistics import median

import extension_trial as ext
import summarize_extension as metrics
from external_reference_coverage import persist_self_recheck
from wide_development import ARMS, LOADERS, PRIVATE, READ, ROOT, RUN, sha


def rpe_cells(cards, live, track):
    past = {r["uid"]: r for r in READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    cells = {}
    for card in cards:
        uid = card["uid"]
        saved = past[uid]
        if card["positions"] != saved["positions"] or card["group"] != saved["group"]:
            raise ValueError("Archived RPEval score has a different source or denominator")
        arms = {**saved["arms"], **{a: {"scores": {track: live[uid, a].get("scores", {}).get(track)}}
                                  for a in ARMS}}
        for arm in (*ARMS, *metrics.RPE_BASES):
            score = metrics.RPE_METRICS["score"]({"arms": arms, "positions": saved["positions"]}, arm, track)
            cells[uid, arm] = ({"primary": score["matched"], "positions": saved["positions"],
                                "full_match": int(score["exact"]), **score["metrics"]} if score else None)
    return cells


def current_transfer_cells(domain, uids, live):
    rows = {uid: live[uid, ARMS[0]] for uid in uids}
    archived = {uid: {**row, "score": None} for uid, row in rows.items()
                if row.get("grade_origin") == "archived_actor"}

    class SavedGrades:
        def stage(self, _stage, jobs, score):
            receipts = {}
            for (uid, address), request in jobs.items():
                _, _, field = address.partition("/")
                row = rows[uid]
                receipts[uid, address] = {
                    "status": row["judge_statuses"].get(field, "UNSCORED"),
                    "answer": row["raw_scores"].get(field),
                    "request_sha256": sha(request),
                }
            return receipts

    # The answer is inherited, but a failed regrade must not inherit the old score.
    if archived:
        ext.score_transfer(list(archived.values()), domain, SavedGrades())
    return {(uid, ARMS[0]): metrics.BASE_METRICS["metrics"](archived.get(uid, row))
            for uid, row in rows.items()}


def native_cells(domain, cards, live):
    uids = {c["uid"] for c in cards}
    if domain == "BenchPreS":
        cells = {(uid, arm): metrics.BASE_METRICS["metrics"]({"benchmark": domain, "score": score})
                 for (uid, arm), score in metrics.bench_refs(cards).items()}
    else:
        past = READ(ROOT / "persist_selected_crossjudge_fr3_v1/private/RESULTS.json")["rows"]
        cells = {(r["uid"], r["arm"]): metrics.persist_value(r["track"], r["qwen"]) for r in past
                 if r["repeat"] == 1 and r["uid"] in uids and r["arm"] in ("RUBRIC", "SELECTED")}
        comparable = persist_self_recheck(uids)
        for row in READ(ROOT / "persist_public_self_recheck_v1/DRAW_1.json")["rows"]:
            if row["uid"] in comparable:
                metrics.put(cells, (row["uid"], "SELF_RECHECK"), metrics.persist_value(row["track"], row["qwen"]))
    cells.update(current_transfer_cells(domain, uids, live))
    return cells


def paired_source_robustness(cards, cells, candidate, reference):
    groups = defaultdict(Counter)
    for card in cards:
        uid = card["uid"]
        x, y = cells.get((uid, candidate)), cells.get((uid, reference))
        if x and y:
            groups[card["group"]].update(delta=x["primary"] - y["primary"], positions=x["positions"])
    rows = [value for _, value in sorted(groups.items()) if value["positions"]]
    if not rows:
        return None
    delta = sum(row["delta"] for row in rows)
    positions = sum(row["positions"] for row in rows)
    beneficial = max(rows, key=lambda row: row["delta"])
    remainder = positions - beneficial["positions"]
    result = {"paired_groups_with_positions": len(rows), "paired_delta_pp": 100 * delta / positions,
              "without_largest_positive_group_pp":
                  100 * (delta - beneficial["delta"]) / remainder if remainder and beneficial["delta"] > 0 else None}
    if len(rows) >= 5:
        generator = Random(20261201)
        draws = []
        for _ in range(2000):
            sample = generator.choices(rows, k=len(rows))
            draws.append(100 * sum(row["delta"] for row in sample) / sum(row["positions"] for row in sample))
        draws.sort()
        result["exposed_source_bootstrap_central_95_pp"] = [draws[50], draws[1949]]
    return result


def compare_scopes(cards, cells, live, contenders, references):
    incumbent = references[0]
    caps = {c["uid"]: cells[c["uid"], incumbent]["positions"] for c in cards}
    scopes = defaultdict(list)
    for card in cards:
        uid = card["uid"]
        scopes["all"].append(card)
        scopes[card["stratum"]].append(card)
        baseline = cells[uid, incumbent]
        protected = (baseline["primary"] == baseline["positions"]
                     and baseline.get("MR", 0) == 0 and baseline.get("completeness", 5) == 5)
        scopes["archived_protection" if protected else "archived_headroom"].append(card)
    pairs = [(a, b) for a in contenders for b in references]
    if len(contenders) == 2:
        pairs.insert(0, (contenders[1], contenders[0]))
    return {label: {
        "groups": len({c["group"] for c in subset}),
        "contender_status": {
            a: dict(Counter(live[c["uid"], a]["actor_status"] if live[c["uid"], a]["actor_status"] != "OK"
                            else "ACTOR_OK_GRADE_MISSING" if not cells[c["uid"], a] else "GRADED"
                            for c in subset)) for a in contenders},
        "common_incumbent": metrics.common(subset, cells, (*contenders, incumbent)),
        "pairs": {f"{a}_vs_{b}": {**metrics.compare(subset, cells, caps, a, b),
                                  "source_robustness": paired_source_robustness(subset, cells, a, b)}
                  for a, b in pairs},
    } for label, subset in scopes.items()}


def cost(wave):
    stats, total = {}, Counter()
    for stage in sorted((RUN / wave).iterdir()):
        records = [READ(p) for p in (stage / "visible").glob("*/record.json")]
        if not records:
            continue
        counts = Counter(r["status"] for r in records)
        usage = [(r.get("usage") or {}).get("total_tokens") for r in records]
        delays = [r["elapsed_seconds"] for r in records if isinstance(r.get("elapsed_seconds"), (int, float))]
        amount = sum(v for v in usage if v is not None)
        retries = sum(r.get("automatic_retries", 0) for r in records)
        stats[stage.name] = {"requests": len(records), "states": counts, "reported_tokens": amount,
                             "usage_unknown": usage.count(None), "median_seconds": median(delays) if delays else None,
                             "automatic_retries": retries}
        total.update(requests=len(records), reported_tokens=amount, usage_unknown=usage.count(None),
                     automatic_retries=retries)
    return {"stages": stats, "total": total}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", choices=("development", "phase_check"))
    parser.add_argument("waves", nargs="*")
    args = parser.parse_args()
    plan = READ(PRIVATE / "FROZEN.json")
    candidate = {w: uids for w, uids in plan["waves"].items()
                 if all(plan["cards"][uid]["partition"] == args.partition for uid in uids)}
    for wave in args.waves:
        if wave not in candidate:
            raise ValueError("Wave is outside the requested partition")
    requested = {w: uids for w, uids in candidate.items() if not args.waves or w in args.waves}
    rows, coverage, costs = {}, {}, {}
    for wave, uids in requested.items():
        settled = RUN / wave / "private/SETTLED.json"
        coverage[wave] = {"assigned": len(uids), "settled": settled.is_file()}
        if not settled.is_file():
            continue
        payload = READ(settled)
        if payload["wave"] != wave:
            raise ValueError("Unexpected settlement file")
        expected = {(uid, a) for uid in uids for a in (ARMS if plan["cards"][uid]["domain"] == "RPEval" else ARMS[:1])}
        actual = {(r["uid"], r["method"]): r for r in payload["rows"]}
        if actual.keys() != expected or len(actual) != len(payload["rows"]) or actual.keys() & rows.keys():
            raise ValueError("Settlement lost, repeated or included unassigned tasks")
        for row in actual.values():
            if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
                raise ValueError("Actor answer changed")
        rows.update(actual)
        costs[wave] = cost(wave)
    results = {}
    for domain in LOADERS:
        cards = [c for c in plan["cards"].values() if c["domain"] == domain and (c["uid"], ARMS[0]) in rows]
        if not cards:
            continue
        if domain == "RPEval":
            results[domain] = {track: compare_scopes(cards, rpe_cells(cards, rows, track), rows, ARMS,
                                                    metrics.RPE_BASES) for track in metrics.RPE_METRICS["TRACKS"]}
        else:
            refs = metrics.BENCH_BASES if domain == "BenchPreS" else metrics.PERSIST_BASES
            results[domain] = compare_scopes(cards, native_cells(domain, cards, rows), rows, ARMS[:1], refs)
    print(json.dumps({"freeze": sha(plan), "partition": args.partition, "coverage": coverage, "results": results,
                      "costs": costs}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
