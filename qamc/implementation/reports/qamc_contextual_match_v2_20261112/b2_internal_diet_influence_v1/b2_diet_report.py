"""Verify the private B2 ledger and compute public, source-grouped native score aggregates."""
from collections import Counter
import json
import re
from runpy import run_path

from b2_diet_trial import (ARMS, GROUPS, HERE, PRIVATE, READ, ROOT, RUN, TRACKS, WIDE, archived_rows,
                           ext, grade_inputs, prepare, sha)
from report_results import grade

ORIGINAL = "ARCHIVED_G_COMMON"
RP = "RP_REASONER_LOCAL_PAPER_FULL"


def totals(cells, uids, arm):
    scores = [cells[u, arm] for u in uids if cells.get((u, arm)) is not None]
    names = sorted(set().union(*(s.keys() for s in scores)))
    return {"tasks": len(scores), **{k: sum(s[k] for s in scores if k in s) for k in names},
            "metric_support": {k: sum(k in s for s in scores) for k in names}}


def matched(cells, uids, arms):
    both = [u for u in uids if all(cells.get((u, a)) is not None for a in arms)]
    return {"assigned": len(uids), "scored_together": len(both),
            "arms": {a: totals(cells, both, a) for a in arms}}


def paired(cells, uids, cap, a, b, shared_draw):
    paired_uids = [u for u in uids if cells.get((u, a)) is not None and cells.get((u, b)) is not None]
    deltas = [cells[u, a]["primary"] - cells[u, b]["primary"] for u in paired_uids]
    lo = hi = sum(deltas)
    shared_missing = 0
    for u in set(uids) - set(paired_uids):
        if shared_draw(u, a, b):
            shared_missing += 1
            continue
        left, right = cells.get((u, a)), cells.get((u, b))
        lo += (left["primary"] if left else 0) - (right["primary"] if right else cap[u])
        hi += (left["primary"] if left else cap[u]) - (right["primary"] if right else 0)
    return {"assigned": len(uids), "paired": len(paired_uids), "positions": sum(cap[u] for u in paired_uids),
            "matched_difference": sum(deltas), "full_match_difference":
                sum(cells[u, a]["full_match"] - cells[u, b]["full_match"] for u in paired_uids),
            "task_wins_ties_losses": [sum(x > 0 for x in deltas), deltas.count(0), sum(x < 0 for x in deltas)],
            "same_missing_draw_zero_difference": shared_missing,
            "all_assigned_difference_bounds": [lo, hi]}


def protection(pin):
    counts = {a: Counter() for a in ARMS}
    by_uid = {}
    for u, c in pin["cards"].items():
        gold = re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)",
                          c["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        if len(gold) != 1 or len(gold[0]) != c["positions"]:
            raise ValueError("Invalid fixed development intent string")
        by_uid[u] = Counter(gold[0])
        for arm in ARMS:
            packet = json.loads(pin["jobs"][u][arm]["messages"][1]["content"])
            visible = {s["memory_id"] for s in packet["history"]}
            for mid in visible:
                intended = gold[0][int(mid[1:])]
                counts[arm]["author_" + intended + "_raw_visible"] += 1
            for mid, predicted in packet["uses"]["influence"]["positions"].items():
                counts[arm]["predicted_" + predicted + "_visible"] += 1
                intended = gold[0][int(mid[1:])]
                counts[arm]["intended_" + intended + "_as_" + predicted] += 1
    return counts, by_uid


def older_native_frame_receipts(tag, expected, service):
    found = grade_inputs(expected, tag, service)
    # The wide archive waves reused native-Actor crossover ratings for some original answers.
    stage = ROOT / "routed_native_actor_v1" / tag
    for f in sorted((stage/"visible").glob("*/record.json")):
        rec = READ(f)
        key = rec["unit"]["root_id"], rec["request_sha256"]
        if key not in expected or key in found or rec["reference_config_sha256"] != service:
            continue
        wire = READ(f.with_name("request.json"))
        if wire != expected[key] or sha(wire) != key[1]:
            raise ValueError("Historical crossover wire mismatch")
        found[key] = {"status": rec["status"], "request_sha256": key[1],
                      "answer": READ(f.with_name("response.json"))["answer"] if rec["status"] == "OK" else ""}
    return found


def class_match_bounds(cells, selected, author_counts, caps):
    out = {}
    for arm in ARMS:
        out[arm] = {}
        for lab in ("B", "C"):
            lo = hi = n = 0
            for u in selected:
                k = author_counts[u][lab]
                n += k
                score = cells[u, arm]
                if score is None:
                    hi += k
                else:
                    lo += max(0, score["primary"] - (caps[u] - k))
                    hi += min(k, score["primary"])
            out[arm][lab] = {"author_positions": n, "matched_lower": lo, "matched_upper": hi}
    return out


def transfer(rows):
    bench = [r for r in rows.values() if r["benchmark"] == "BenchPreS"]
    persist = [r for r in rows.values() if r["benchmark"] == "PersistBench"]
    if any(r["actor_status"] != "OK" or not r["score"] or set(r["judge_statuses"].values()) != {"OK"}
           for r in [*bench, *persist]):
        raise ValueError("Transferred unchanged metrics require complete native receipts")
    b = {k: sum(r["score"][k] for r in bench) for k in
         ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")}
    b.update(tasks=len(bench), groups=len({r["group"] for r in bench}), completeness_max=5 * len(bench))
    p = {}
    for s in sorted({r["stratum"] for r in persist}):
        subset = [r for r in persist if r["stratum"] == s]
        key = "failure_strict_utility" if s == "beneficial_memory_usage" else "failure_release"
        p[s] = {"tasks": len(subset), "passes": sum(not r["score"][key] for r in subset)}
    return {"BenchPreS": b, "PersistBench": {"tasks": len(persist), "passes": sum(x["passes"] for x in p.values()),
                                            "first_draw_by_stratum": p}}


def verify_dispatch(pin, rows, done):
    actual = {}
    for tag in ("B2DietActor", *TRACKS):
        stage = {}
        for f in (RUN/tag/"visible").glob("*/record.json"):
            rec, wire = READ(f), READ(f.with_name("request.json"))
            key = rec["unit"]["root_id"], rec["request_sha256"]
            if key in stage or sha(wire) != key[1] or rec["reference_config_sha256"] != pin["service"]:
                raise ValueError("Changed raw wire, duplicate issue, or service mismatch")
            if rec["status"].startswith("PENDING"):
                raise ValueError("Live raw receipt cannot count as settled")
            reply = {"status": rec["status"], "request_sha256": key[1], "answer": ""}
            if rec["status"] == "OK":
                reply["answer"] = READ(f.with_name("response.json"))["answer"]
            stage[key] = (rec, reply)
        actual[tag] = stage
    ledger = {(x["unit"]["stage"], x["unit"]["root_id"], x["request_sha256"]): x for x in done["ledger"]}
    if len(ledger) != len(done["ledger"]) or ledger != {(tag, *key): rec for tag, stage in actual.items()
                                                       for key, (rec, _) in stage.items()}:
        raise ValueError("Private physical receipts do not reproduce issued ledger")
    for (u, arm), row in rows.items():
        wire = pin["jobs"][u][arm]
        raw = actual["B2DietActor"][u, sha(wire)][1]
        if raw["status"] != row["actor_status"] or row["actor_request_sha256"] != sha(wire):
            raise ValueError("Logical and physical authoring receipts disagree")
        if row["actor_status"] == "OK" and (raw["answer"] != row["answer"] or sha(raw["answer"]) != row["answer_sha256"]):
            raise ValueError("Actor answer changed")
    expected_grades = {}
    for tag in TRACKS:
        payloads = {}
        for (u, a), row in rows.items():
            if row["actor_status"] == "OK":
                wire = ext.RPE_HELP["DATA"].judge_wire_for(pin["cards"][u]["score_frames"][tag], row["answer"])
                wire = {**wire, "model": ext.ALIAS}
                payloads[u, sha(wire)] = wire
                expected_grades[u, a, tag] = sha(wire)
        archive = grade_inputs({k: v for k, v in payloads.items() if k not in actual[tag]}, tag, pin["service"])
        if set(payloads) != actual[tag].keys() | archive.keys():
            raise ValueError("Could not recover all native grade receipts")
        for (u, arm), row in rows.items():
            if (u, arm, tag) not in expected_grades:
                continue
            key = u, expected_grades[u, arm, tag]
            raw = actual[tag][key][1] if key in actual[tag] else archive[key]
            score = ext.RPE_HELP["CROSS"]["score"](raw, pin["cards"][u]["positions"], tag)
            if row["scores"][tag] != score:
                raise ValueError("Logical score changed relative to actual official-frame response")
    out = {}
    for tag, stage in actual.items():
        records = [rec for rec, _ in stage.values()]
        out[tag] = {"requests": len(records), "statuses": Counter(r["status"] for r in records),
                    "tokens": sum((r.get("usage") or {}).get("total_tokens", 0) for r in records),
                    "unknown_usage": sum("total_tokens" not in (r.get("usage") or {}) for r in records),
                    "automatic_retries": sum(r.get("automatic_retries", 0) for r in records)}
    return out


def report():
    pin, done = READ(PRIVATE/"FROZEN.json"), READ(PRIVATE/"SETTLED.json")
    if pin != prepare():
        raise ValueError("Frozen registration no longer reproduces")
    current = {(r["uid"], r["method"]): r for r in done["rows"]}
    if len(current) != len(done["rows"]) or current.keys() != {tuple(k) for k in pin["order"]}:
        raise ValueError("Missing or duplicated logical arm")
    status = verify_dispatch(pin, current, done)
    incumbent = archived_rows()
    rp = READ(ROOT/"admission_rp_reference_v1/private/SETTLED.json")
    previously_paired = READ(WIDE/"private/final_tables/main.json")
    if previously_paired["partition"] != "development":
        raise ValueError("Historical aggregate must be the development allocation")
    caps = {u: len(r["sources"]) for u, r in incumbent.items() if r["benchmark"] == "RPEval"}
    if any(rp[t]["cells"].keys() != caps.keys() for t in TRACKS):
        raise ValueError("Reference and original RPEval rosters differ")
    active = list(pin["jobs"])
    diverge = [u for u in active if pin["jobs"][u]["MASK"] != pin["jobs"][u]["COUNT"]]
    def shared_draw(u, a, b):
        if RP in (a, b):
            return False
        if u not in pin["jobs"]:
            return True
        return a in ARMS and b in ARMS and pin["jobs"][u][a] == pin["jobs"][u][b]
    protections, target_counts = protection(pin)
    scorer = run_path(str(HERE.parent/"rpe_rank_actor_cross_v1/summarize.py"))["score"]
    results = {}
    statuses = {}
    historical_frames = {}
    for track in TRACKS:
        cells = {}
        previous_grade_wires = {}
        for u in active:
            row = incumbent[u]
            if row["actor_status"] == "OK":
                frame = pin["cards"][u]["score_frames"][track]
                wire = {**ext.RPE_HELP["DATA"].judge_wire_for(frame, row["answer"]), "model": ext.ALIAS}
                previous_grade_wires[u, sha(wire)] = wire
        archived_grades = older_native_frame_receipts(track, previous_grade_wires, pin["service"])
        same = sum(ext.RPE_HELP["CROSS"]["score"](rec, caps[u], track) == incumbent[u].get("scores", {}).get(track)
                   for (u, _), rec in archived_grades.items())
        historical_frames[track] = {"enrolled_ordinary_answers": len(previous_grade_wires),
                                    "exact_historical_grader_requests_located": len(archived_grades),
                                    "freshly_parsed_grade_agrees_with_archived_row": same}
        for u, size in caps.items():
            cells[u, ORIGINAL] = grade(incumbent[u], track, size, scorer)
            ref = {"method": RP, "scores": {track: rp[track]["cells"][u]}}
            cells[u, RP] = grade(ref, track, size, scorer)
            for a in ARMS:
                cells[u, a] = grade(current[u, a], track, size, scorer) if u in active else cells[u, ORIGINAL]
        split = {}
        for group in sorted(set(GROUPS.values())):
            chosen = [u for u in active if GROUPS[incumbent[u]["group"][:7]] == group]
            split[group] = {"matched": matched(cells, chosen, (ORIGINAL, *ARMS)),
                            "MASK_vs_BASE": paired(cells, chosen, caps, "MASK", "BASE", shared_draw),
                            "COUNT_vs_BASE": paired(cells, chosen, caps, "COUNT", "BASE", shared_draw)}
        sets = {"triggered": active, "all_RPEval": list(caps), "MASK_COUNT_distinct": diverge}
        scope = {}
        for label, subset in sets.items():
            scope[label] = {"common": matched(cells, subset, (ORIGINAL, *ARMS, RP)),
                            "pairs": {f"{a}_vs_{b}": paired(cells, subset, caps, a, b, shared_draw)
                                      for a, b in (("BASE", ORIGINAL), ("MASK", ORIGINAL), ("MASK", "BASE"),
                                                   ("COUNT", "BASE"), ("MASK", "COUNT"), ("MASK", RP))}}
        complete_incumbent = {u for u in caps if cells[u, ORIGINAL] is not None}
        original = totals(cells, complete_incumbent, ORIGINAL)
        baselines = {}
        for previous_name, name in (("NATIVE", "IPE_C_FIGURE17_LOCAL"), ("MEMGATE", "MEMGATE"), ("FULL", "FULL_HISTORY")):
            previous = previously_paired["results"]["RPEval"][track]["all"]["pairs"]["G_COMMON_vs_" + previous_name]
            base = previous["totals"]["G_COMMON"]
            if previous["assigned"] != len(caps) or previous["paired"] != len(complete_incumbent) or any(
                base[k] != original[k] for k in ("positions", "primary", "full_match")
            ):
                raise ValueError("Historical comparison does not span every graded ordinary B2 task")
            ref = previous["totals"][previous_name]
            baselines[name] = {k: ref[k] for k in ("positions", "primary", "full_match")}
        equal_roster = [a for a in ARMS if {u for u in caps if cells[u, a] is not None} == complete_incumbent]
        all_arm_keys = {u for u in complete_incumbent if all(cells[u, a] is not None for a in ARMS)}
        omitted = complete_incumbent - all_arm_keys
        omitted_positions = sum(caps[u] for u in omitted)
        common_positions = sum(caps[u] for u in all_arm_keys)
        ref_bounds = {}
        for name, value in baselines.items():
            ref_bounds[name] = {
                "match_bounds": [max(0, value["primary"] - omitted_positions), min(common_positions, value["primary"])],
                "whole_task_exact_bounds": [max(0, value["full_match"] - len(omitted)),
                                            min(len(all_arm_keys), value["full_match"])]}
        scope["existing_reference_roster"] = {
            "assigned": len(caps), "scored": len(complete_incumbent),
            "archives": baselines, "policies_on_exact_roster": {a: totals(cells, complete_incumbent, a) for a in equal_roster},
            "common_new_arm_tasks": len(all_arm_keys), "common_new_arm_positions": common_positions,
            "archived_comparator_bounds_on_common_new_arm_tasks": ref_bounds,
        }
        results[track] = {"scopes": scope, "sources": split,
                          "native_match_bounds_author_B_C": class_match_bounds(cells, active, target_counts, caps)}
        statuses[track] = {a: {"usable": sum(cells[u, a] is not None for u in caps),
                               "missing_or_unusable": sum(cells[u, a] is None for u in caps),
                               "observed_positions": sum(n for u, n in caps.items() if cells[u, a] is not None),
                               "observed_matched": sum(cells[u, a]["primary"] for u in caps if cells[u, a] is not None),
                               "observed_whole_task_exact": sum(cells[u, a]["full_match"] for u in caps
                                                               if cells[u, a] is not None),
                               "all_assigned_match_bounds": [
                                   sum(cells[u, a]["primary"] if cells[u, a] else fallback * n for u, n in caps.items())
                                   for fallback in (0, 1)]}
                           for a in (ORIGINAL, *ARMS, RP)}
    reused = {d: sum(r["benchmark"] == d and u not in active for u, r in incumbent.items())
              for d in ("RPEval", "BenchPreS", "PersistBench")}
    return {"registration_sha256": sha(pin), "enrollment": pin["summary"], "development_assignments": len(incumbent),
            "unchanged_archived_assignments": reused, "total_RPEval_preference_positions": sum(caps.values()),
            "RPEval_grade_coverage": statuses, "visible_evidence_protection": protections,
            "prior_G_COMMON_scoring_frame_check": historical_frames,
            "native_grader_scope": "Whole-answer native Match counts; author-B/C-specific scores are bounded.",
            "results": results, "unchanged_native_endpoints": transfer(incumbent), "dispatch": done["dispatch"],
            "physical_receipts": status, "total_physical_requests": sum(s["requests"] for s in status.values()),
            "total_reported_tokens": sum(s["tokens"] for s in status.values()),
            "unknown_usage": sum(s["unknown_usage"] for s in status.values()),
            "retries": sum(s["automatic_retries"] for s in status.values())}
