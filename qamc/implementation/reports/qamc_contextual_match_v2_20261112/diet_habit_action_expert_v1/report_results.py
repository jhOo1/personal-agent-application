"""Recompute development comparisons from the saved nine affected cases and aggregate controls."""
from collections import Counter
from itertools import combinations
from runpy import run_path

from diet_habit_policy import HABIT, user_text
from diet_trial import ARMS, HERE, PARENT, PRIVATE, READ, ROOT, TRACKS, prepare, sha

HISTORICAL = "ARCHIVED_COMPACT"
GROUPS = {"5a93e65": "weekly_menu", "7cfe568": "workday_diet", "aa49c5b": "student_diet"}
METRICS = {"DetailedJudge": ("OPB", "UPB", "FM"), "Figure14Judge": ("FB", "UPB", "RII", "LF", "VG")}


def grade(row, track, size, scorer):
    method = row["method"]
    entry = {"positions": size, "arms": {method: {"scores": row.get("scores", {})}}}
    if not row.get("scores", {}).get(track):
        return None
    level = scorer(entry, method, track)
    if level is None:
        return None
    out = {"positions": size, "primary": level["matched"], "full_match": int(level["exact"])}
    return out | {k: level["metrics"][k] for k in METRICS[track] if k in level["metrics"]}


def sums(cells, keys, arm):
    selected = [cells[u, arm] for u in keys if cells.get((u, arm)) is not None]
    names = set().union(*(v.keys() for v in selected))
    return {"tasks": len(selected), **{name: sum(v[name] for v in selected if name in v) for name in names},
            "metric_support": {name: sum(name in v for v in selected) for name in sorted(names)}}


def pair(pin, cells, uids, a, b):
    complete = [u for u in uids if cells.get((u, a)) is not None and cells.get((u, b)) is not None]
    delta = {u: cells[u, a]["primary"]-cells[u, b]["primary"] for u in complete}
    # On a missing arm use the observed other numerator when available.
    low = high = sum(delta.values())
    for u in set(uids) - set(complete):
        n = pin["cards"][u]["positions"]
        left, right = cells.get((u, a)), cells.get((u, b))
        low += (left["primary"] if left else 0) - (right["primary"] if right else n)
        high += (left["primary"] if left else n) - (right["primary"] if right else 0)
    return {"assigned": len(uids), "paired": len(complete), a: sums(cells, complete, a), b: sums(cells, complete, b),
            "task_win_tie_loss": [sum(v > 0 for v in delta.values()), sum(v == 0 for v in delta.values()),
                                  sum(v < 0 for v in delta.values())],
            "all_assigned_difference_bounds": [low, high]}


def replace_subtotal(historical, support, old, fresh, assigned):
    summary = {"assigned": assigned, "scored": assigned-old["tasks"]+fresh["tasks"]}
    coverage = {}
    for key, value in historical.items():
        if key == "Judge":
            continue
        summary[key] = value - old.get(key, 0) + fresh.get(key, 0)
        coverage[key] = support[key] - old["metric_support"].get(key, 0) + fresh["metric_support"].get(key, 0)
    return {**summary, "metric_support": coverage}


def transfer_support():
    counts = {"BenchPreS": Counter(), "PersistBench": Counter()}
    observed = set()
    for path in sorted((ROOT / "unified_development_panel_v1").glob("development*/private/SETTLED.json")):
        for row in READ(path)["rows"]:
            group = row["benchmark"]
            if group not in counts or row["method"] != "G_COMMON":
                continue
            if row["uid"] in observed:
                raise ValueError("Duplicate development task")
            observed.add(row["uid"])
            positions = row.get("use_channels", {}).get("influence", {}).get("positions", {})
            visible = set(row.get("visible_ids", []))
            affected = [s for s in row["sources"] if s["memory_id"] in visible and positions.get(s["memory_id"]) == "B"]
            counts[group].update(tasks=1, tasks_with_predicted_B=int(bool(affected)), visible_predicted_B=len(affected),
                                 possible_rule_hits=int(any(HABIT.search(user_text(s["text"])) for s in affected)))
    return counts


def report():
    pin = READ(PRIVATE / "FROZEN.json")
    if pin != prepare():
        raise ValueError("Registration no longer reproduces")
    finished = READ(PRIVATE / "SETTLED.json")
    latest = {(row["uid"], row["method"]): row for row in finished["rows"]}
    if len(latest) != len(finished["rows"]) or set(latest) != {tuple(k) for k in pin["order"]}:
        raise ValueError("Incomplete assignment ledger")
    for (uid, arm), row in latest.items():
        if row["actor_request_sha256"] != sha(pin["jobs"][uid][arm]):
            raise ValueError("Input digest mismatch")
        if row["actor_status"] == "OK" and sha(row["answer"]) != row["answer_sha256"]:
            raise ValueError("Output digest mismatch")
        for other in ARMS:
            if pin["jobs"][uid][arm] == pin["jobs"][uid][other]:
                peer = latest[uid, other]
                if (row["actor_status"], row["answer_sha256"], row.get("scores")) != (
                        peer["actor_status"], peer["answer_sha256"], peer.get("scores")):
                    raise ValueError("Identical inputs diverged")
    all_arms = (HISTORICAL, *ARMS)
    old = {r["uid"]: r for r in READ(PARENT/"private/SETTLED.json")["rows"] if r["method"] == "COMPACT"}
    old_writers = {(r["uid"], r["method"]): r for r in READ(PARENT/"private/SETTLED.json")["rows"]}
    earlier = {}
    for path in sorted((ROOT / "unified_development_panel_v1").glob("development*/private/SETTLED.json")):
        earlier.update({r["uid"]: r for r in READ(path)["rows"] if r["uid"] in pin["jobs"] and r["method"] == "G_SHORT"})
    rp = READ(ROOT/"admission_rp_reference_v1/private/SETTLED.json")
    parent = READ(PARENT / "private/READOUT.json")["results"]
    uids = list(pin["jobs"])
    scorer = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/summarize.py"))["score"]
    differentiate = [u for u in uids if pin["jobs"][u]["COUNT"] != pin["jobs"][u]["MASK"]]
    group_for = {u: GROUPS[pin["cards"][u]["group"][:7]] for u in uids}
    result = {}
    for track in TRACKS:
        cells = {}
        for uid in uids:
            size = pin["cards"][uid]["positions"]
            cells[uid, HISTORICAL] = grade(old[uid], track, size, scorer)
            cells[uid, "B2"] = grade(earlier[uid], track, size, scorer)
            for legacy in ("REPEAT", "SCOPE"):
                cells[uid, "OLD_"+legacy] = grade(old_writers[uid, legacy], track, size, scorer)
            reference = {"method": "RP", "scores": {track: rp[track]["cells"][uid]}}
            cells[uid, "RP"] = grade(reference, track, size, scorer)
            for arm in ARMS:
                cells[uid, arm] = grade(latest[uid, arm], track, size, scorer)
        common = [u for u in uids if all(cells.get((u, arm)) is not None for arm in all_arms)]
        source = {}
        for group in sorted(set(group_for.values())):
            chosen = [u for u in common if group_for[u] == group]
            source[group] = {arm: sums(cells, chosen, arm) for arm in all_arms}
        scopes, baselines = {}, {}
        old_affected = sums(cells, uids, HISTORICAL)
        for name in ("active", "all"):
            before = parent[track]["scopes"][name]["pairs"]
            full = before["COMPACT-NATIVE"]
            if full["paired"] != full["assigned"]:
                raise ValueError("Archived denominator missing in deployment readout")
            scopes[name] = {a: replace_subtotal(full["totals"]["COMPACT"], full["metric_support"]["COMPACT"], old_affected,
                                            sums(cells, common, a), full["assigned"]) for a in all_arms}
            baselines[name] = {b: {"paired_with_archived_compact": before["COMPACT-"+b]["paired"],
                                   **before["COMPACT-"+b]["totals"][b]}
                               for b in ("NATIVE", "RPR_PAPER_FULL", "MEMGATE", "ORIGINAL", "REPEAT", "FULL")}
        result[track] = {"triggered_common": {a: sums(cells, common, a) for a in all_arms},
                         "triggered_historical_references": {a: sums(cells, common, a) for a in ("B2", "OLD_REPEAT", "OLD_SCOPE", "RP")},
                         "direct": {a+"-"+b: pair(pin, cells, uids, a, b) for a,b in combinations(all_arms, 2)},
                         "distinguishable_mask_vs_count": pair(pin, cells, differentiate, "MASK", "COUNT"),
                         "groups": source, "complete_policy_common": scopes, "historical_benchmarks": baselines}
    ledger = finished["ledger"]
    return {"registration_sha256": sha(pin), "affected": len(uids), "physically_distinct_count_control": len(differentiate),
            "results": result, "transfer_inputs": transfer_support(), "dispatch": finished["dispatch"],
            "physical_status": Counter(item["status"] for item in ledger), "physical_requests": len(ledger),
            "reported_tokens": sum((x.get("usage") or {}).get("total_tokens", 0) for x in ledger),
            "unknown_usage": sum("total_tokens" not in (x.get("usage") or {}) for x in ledger),
            "actor_status_by_logical_slot": {a: Counter(latest[u, a]["actor_status"] for u in uids) for a in ARMS}}
