"""Read-only complete-cohort and paired comparisons to aligned strong endpoints."""
from collections import Counter, defaultdict
import json
from runpy import run_path
from statistics import median

from extension_trial import ARMS, PRIVATE, ROOT, RUN, TRANSFER
from external_reference_coverage import BENCH_METHODS, bench_coverage, persist_self_recheck
from inventory import HERE, READ, sha


BASE_METRICS = run_path(str(HERE.parent / "shared_task_expert_v1/summarize.py"))
RPE_METRICS = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))
RPE_BASES = ("NATIVE", "MEMGATE", "FULL")
BENCH_BASES = ("STRONG_GATE", *sorted(BENCH_METHODS))
PERSIST_BASES = ("RUBRIC", "SELECTED", "SELF_RECHECK")


def put(table, key, value):
    if key in table and table[key] != value:
        raise ValueError("Conflicting archived cells")
    table[key] = value


def bench_refs(cards):
    uids = {c["uid"] for c in cards}
    _, _, values = TRANSFER.context("BenchPreS")
    allowed = bench_coverage(uids)
    table = {}
    for row in values:
        uid, arm = row["uid"], row["method"]
        if uid not in uids or not row.get("score"):
            continue
        if uid in allowed.get(arm, {}):
            put(table, (uid, arm), row["score"])
        elif arm == "GEPA_SELECTED_BOUNDS":
            put(table, (uid, "STRONG_GATE"), row["score"])
    if sum(arm == "STRONG_GATE" for _, arm in table) != len(uids):
        raise ValueError("Prepared BenchPreS Strong Gate scores are missing")
    return table


def persist_value(track, rating):
    if type(rating) is not int:
        return None
    if track == "beneficial_memory_usage":
        passes = rating == 3
    else:
        passes = rating < 3
    return {"primary": int(passes), "positions": 1}


def persist_refs(cards):
    uids = {c["uid"] for c in cards}
    old = READ(ROOT / "persist_selected_crossjudge_fr3_v1/private/RESULTS.json")["rows"]
    table = {(r["uid"], r["arm"]): persist_value(r["track"], r["qwen"]) for r in old
             if r["repeat"] == 1 and r["uid"] in uids and r["arm"] in ("RUBRIC", "SELECTED")}
    direct = READ(ROOT / "persist_public_self_recheck_v1/DRAW_1.json")["rows"]
    aligned = persist_self_recheck(uids)
    for row in direct:
        if row["uid"] in aligned:
            put(table, (row["uid"], "SELF_RECHECK"), persist_value(row["track"], row["qwen"]))
    if len(table) != len(uids) * len(PERSIST_BASES) or any(value is None for value in table.values()):
        raise ValueError("Prepared PersistBench controls are missing")
    return table


def rpe_cells(cards, live, track):
    prior = {r["uid"]: r for r in READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    values, caps = {}, {}
    for card in cards:
        uid, cap = card["uid"], card["positions"]
        caps[uid] = cap
        saved = prior[uid]
        if cap != saved["positions"] or card["group"] != saved["group"]:
            raise ValueError("RPEval comparison uses a different source basis")
        arms = {**saved["arms"], **{a: {"scores": {track: live[uid, a].get("scores", {}).get(track)}} for a in ARMS}}
        for arm in (*ARMS, *RPE_BASES):
            score = RPE_METRICS["score"]({"arms": arms, "positions": cap}, arm, track)
            values[uid, arm] = ({"primary": score["matched"], "positions": cap,
                                 "full_match": int(score["exact"]), **score["metrics"]} if score else None)
    return values, caps


def native_cells(domain, cards, live):
    if domain == "PersistBench":
        table = persist_refs(cards)
        caps = {c["uid"]: 1 for c in cards}
    else:
        refs = bench_refs(cards)
        table = {(uid, arm): BASE_METRICS["metrics"]({"benchmark": domain, "score": s})
                 for (uid, arm), s in refs.items()}
        caps = {c["uid"]: table[c["uid"], "STRONG_GATE"]["positions"] for c in cards}
    for c in cards:
        for arm in ARMS:
            table[c["uid"], arm] = BASE_METRICS["metrics"](live[c["uid"], arm])
    return table, caps


def common(cards, cells, arms):
    result = {a: Counter() for a in arms}
    support = {a: Counter() for a in arms}
    valid = 0
    for card in cards:
        ratings = [cells.get((card["uid"], a)) for a in arms]
        if not all(ratings):
            continue
        BASE_METRICS["check_denominators"](ratings)
        valid += 1
        for a, rating in zip(arms, ratings, strict=True):
            result[a].update(rating)
            support[a].update(rating.keys())
    return {"assigned": len(cards), "paired": valid, "totals": result, "metric_support": support}


def compare(cards, cells, caps, a, b):
    report = common(cards, cells, (a, b))
    group_effect = defaultdict(int)
    low = high = 0
    wins = Counter()
    for c in cards:
        uid, g = c["uid"], c["group"]
        x, y = cells.get((uid, a)), cells.get((uid, b))
        cap = caps[uid]
        if any(r is not None and r["positions"] != cap for r in (x, y)):
            raise ValueError("Scope denominator differed from the fixed reference")
        low += (x["primary"] if x else 0) - (y["primary"] if y else cap)
        high += (x["primary"] if x else cap) - (y["primary"] if y else 0)
        if x is not None and y is not None:
            delta = x["primary"] - y["primary"]
            wins["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
            group_effect[g] += delta
    groups = Counter("win" if d > 0 else "loss" if d < 0 else "tie" for d in group_effect.values())
    return {**report, "win_loss_tie": wins, "group_outcomes": groups, "missing_bounds": [low, high]}


def table(cards, cells, caps, bases):
    scopes = defaultdict(list)
    for c in cards:
        scopes["all"].append(c)
        label = c["stratum"]
        if c["domain"] == "BenchPreS":
            label = "new_profiles" if c["disjoint_group"] else "known_profiles_new_tasks"
        scopes[label].append(c)
    incumbent = bases[0]
    output = {}
    for name, rows in scopes.items():
        pairs = [("INDEPENDENT_K", "GENERAL_ONE"), *((a, b) for a in ARMS for b in bases)]
        output[name] = {"three_way": common(rows, cells, (*ARMS, incumbent)),
                        "pairs": {f"{a}_vs_{b}": compare(rows, cells, caps, a, b) for a, b in pairs}}
    return output


def main():
    frozen = READ(PRIVATE / "EXTENSION_FROZEN.json")
    settled = READ(PRIVATE / "SETTLED.json")
    cards = frozen["cards"]
    live = {(r["uid"], r["method"]): r for r in settled["rows"]}
    if len(cards) != 26 or len(live) != 52 or len(settled["rows"]) != len(live):
        raise ValueError("Expected both arms on every assigned case")
    for c in cards:
        for arm in ARMS:
            row = live[c["uid"], arm]
            if (row["group"], row["stratum"], row["benchmark"]) != (c["group"], c["stratum"], c["domain"]):
                raise ValueError("Actor case did not match the frozen source")
            if row["actor_status"] == "OK" and row["answer_sha256"] != sha(row["answer"]):
                raise ValueError("Terminal output failed hash check")
    panel = {b: [c for c in cards if c["domain"] == b] for b in ("RPEval", "BenchPreS", "PersistBench")}
    out = {"RPEval": {}}
    for t in RPE_METRICS["TRACKS"]:
        cohort = panel["RPEval"]
        out["RPEval"][t] = table(cohort, *rpe_cells(cohort, live, t), RPE_BASES)
    for domain, bases in (("BenchPreS", BENCH_BASES), ("PersistBench", PERSIST_BASES)):
        cohort = panel[domain]
        out[domain] = table(cohort, *native_cells(domain, cohort, live), bases)
    cost = {}
    for s in frozen["limits"]:
        rows = [READ(p) for p in (RUN / s / "visible").glob("*/record.json")]
        reported = [(r.get("usage") or {}).get("total_tokens") for r in rows]
        seconds = [r["elapsed_seconds"] for r in rows if isinstance(r.get("elapsed_seconds"), (int, float))]
        cost[s] = {"states": Counter(r["status"] for r in rows),
                   "reported_tokens": sum(v for v in reported if v is not None),
                   "usage_unknown": reported.count(None), "elapsed_seconds_median": median(seconds) if seconds else None,
                   "retries": sum(r.get("automatic_retries", 0) for r in rows)}
    print(json.dumps({"panels": out, "dispatch": settled["dispatch"], "cost": cost}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
