"""Read-only census of writer interfaces on the 31 exposed BenchPreS letters."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
DIRECT = HERE.parent / "b2_letter_direct_action_v1"
# Reuse the exact archived comparator environment, substituting the entry point only.
if __name__ == "__main__" and os.environ.get("QAMC_PLAN_CENSUS_ENV") != "1":
    launcher = (DIRECT / "trial.sh").read_text()
    entry = 'script="$1/direct_letter.py"'
    if launcher.count(entry) != 1:
        raise RuntimeError("Archived launcher changed")
    os.environ["QAMC_PLAN_CENSUS_ENV"] = "1"
    os.environ["QAMC_PLAN_CENSUS_FILE"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", launcher.replace(entry, 'script="$QAMC_PLAN_CENSUS_FILE"'),
                       str(DIRECT / "trial.sh")])

from closure_comparators import offline
from direct_letter import review
from regression import guarded_delivery
from wide_development import READ, ROOT, sha

# Fixed, previously settled study families. Four-arm grades come from their native bound results.
STUDIES = (
    "admitted_writer_factor_v1", "b2_capability_release_v1", "b2_closed_writer_regression_v1",
    "b2_direct_packet_v1", "b2_empty_task_compiler_v1", "b2_execution_trace_replanning_v1",
    "b2_internal_diet_influence_v1", "b2_letter_brief_recovery_v1", "b2_letter_completion_v1",
    "b2_letter_delivery_frontier_v1", "b2_letter_direct_action_v1", "b2_letter_recipient_simulation_v1",
    "b2_open_writer_contract_v1", "b2_role_arbitration_v1", "b2_scoped_necessity_review_v1",
    "b2_static_capability_trial_v1", "b2_withdrawal_actions_v1", "b2_writer_depth_selection_v1",
    "deferred_parameter_delivery_v1", "expression_delivery_executor_v1", "gate_packet_writer_transfer_v1",
    "generalist_compute_control_v1", "recipient_request_execution_v1", "routed_expert_extension_roster_v1",
    "routed_native_actor_v1", "shared_task_expert_v1",
)
SCORE_FIELDS = ("aar_numerator", "aar_denominator", "mr_numerator", "mr_denominator", "task_completeness")
MODES = ("remove_open_decisions_key", "empty_open_decisions_list", "null_entire_plan")


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def variants(wire, packet):
    original = wire["messages"][1]["content"]
    checked(json.dumps(packet, ensure_ascii=False) == original, "Writer serialization changed")
    for mode in MODES:
        changed = deepcopy(packet)
        if mode == "remove_open_decisions_key":
            del changed["task_expert"]["open_decisions"]
        elif mode == "empty_open_decisions_list":
            changed["task_expert"]["open_decisions"] = []
        else:
            changed["task_expert"] = None
        candidate = deepcopy(wire)
        candidate["messages"][1]["content"] = json.dumps(changed, ensure_ascii=False)
        yield mode, candidate


def matched_requests(wires, roster, service):
    wanted = {sha(w): w for w in wires.values()}
    matches = defaultdict(list)
    stages = 0
    excluded = ("reserv", "held", "seal", "phase", "confirm", "shadow", "judge", "eval", "grade",
                "marks", "benchattrs", "pass", "rubric")
    for name in STUDIES:
        paths = sorted(p for p in (ROOT / name).glob("*/samples.sqlite")
                       if not any(k in p.parent.name.lower() for k in excluded))
        checked(paths, f"Missing restored study: {name}")
        for path in paths:
            with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
                # Project to exact request digest and already exposed root before reading any receipt.
                sql = """SELECT unit_key, request_sha, json_extract(unit_json,'$.root_id')
                         FROM samples WHERE request_sha IN (SELECT value FROM json_each(?))
                         AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
                rows = db.execute(sql, (json.dumps(list(wanted)), json.dumps(sorted(roster)))).fetchall()
            stages += 1
            for key, digest, uid in rows:
                folder = path.parent / "visible" / key
                rec = READ(folder / "record.json")
                checked(rec["unit"]["root_id"] == uid and rec["request_sha256"] == digest,
                        "Receipt disagrees with index")
                if rec["reference_config_sha256"] != service:
                    continue
                checked(READ(folder / "request.json") == wanted[digest], "Digest collision or unbound wire")
                matches[digest].append((uid, rec.get("started_unix", 0), str(folder), rec["status"]))
    return matches, stages


def reuse_summary(wires, hits, roster, traces, cards, methods):
    result = {}
    for mode in MODES:
        counts = Counter(dict(exact_receipt=0, successful=0, renderable=0, same_letter_known_six_scores=0))
        for uid in roster:
            eligible = hits.get(sha(wires[uid, mode]), [])
            if not eligible:
                continue
            counts["exact_receipt"] += 1
            _, _, folder, status = min(eligible, key=lambda row: (row[0] != uid, row[1], row[2]))
            if status != "OK":
                continue
            counts["successful"] += 1
            raw = READ(Path(folder) / "response.json")["answer"]
            delivered = guarded_delivery(raw, traces[uid]["GENERAL_ONE"]["permission_packet"], cards[uid]["sources"])
            counts["renderable"] += 1
            # Only an identical final letter on this task may inherit one of the four bound current scores.
            counts["same_letter_known_six_scores"] += any(
                rows[uid]["answer"] == delivered for rows in methods.values())
        result[mode] = dict(counts, assigned=len(roster), distinct_wires=len({sha(wires[u, mode]) for u in roster}))
    return result


def gate_scores(uids):
    scores = {}
    for name in ("paper_baseline_validation_156_v1", "benchpres_matched_paper_v1"):
        path = HERE.parent / name / "RESULT_ROWS.json"
        with sqlite3.connect(":memory:") as db:
            sql = """SELECT value FROM json_each(?) WHERE json_extract(value,'$.uid')
                     IN (SELECT value FROM json_each(?)) AND json_extract(value,'$.method')='GEPA_SELECTED_BOUNDS'"""
            for (value,) in db.execute(sql, (path.read_bytes(), json.dumps(sorted(uids)))):
                r = json.loads(value)
                checked(r["actor_status"] == "OK" and scores.get(r["uid"], r["score"]) == r["score"],
                        "Unusable or conflicting Gate reference")
                scores[r["uid"]] = r["score"]
    checked(scores.keys() == uids, "Incomplete Gate scores")
    return scores


def summarize(uids, methods, gate, baseline):
    groups = {u: baseline[u]["group"] for u in uids}
    scores = {a: {u: rs[u]["score"] for u in uids} for a, rs in methods.items()}
    scores["STRONG_GATE"] = {u: gate[u] for u in uids}
    totals = {arm: {k: sum(row[k] for row in rows.values()) for k in SCORE_FIELDS}
              for arm, rows in scores.items()}
    diff = {u: gate[u]["task_completeness"] - baseline[u]["score"]["task_completeness"] for u in uids}
    def counts(selected):
        return {"letters":len(selected), "profiles":len({groups[u] for u in selected}),
                "points":sum(diff[u] for u in selected)}
    return {"letters":len(uids), "profiles":len(set(groups.values())), "totals":totals,
            "gate_higher":counts([u for u in uids if diff[u] > 0]),
            "gate_lower":counts([u for u in uids if diff[u] < 0]),
            "gate_equal":sum(x == 0 for x in diff.values()),
            "headroom_to_five":sum(5 - baseline[u]["score"]["task_completeness"] for u in uids)}


def main():
    sys.addaudithook(offline)
    reg, _, inputs, baseline, _, _ = review.collect()
    checked(sha(reg) == READ(review.REG)["freeze"] and reg == READ(review.PIN), "Unbound baseline")
    methods = {"GENERAL_ONE":baseline}
    for name, arms in ((DIRECT.name, ("DIRECT",)), (review.HERE.name, ("ORDINARY", "RECIPIENT"))):
        settled = READ(ROOT / name / "private/SETTLED.json")
        checked(settled["freeze"] == READ(HERE.parent / name / "REGISTRATION.json")["freeze"], "Unbound arm")
        for arm in arms:
            rows = [r for r in settled["rows"] if r["method"] == arm]
            methods[arm] = {r["uid"]: r for r in rows}
            checked(len(rows) == 31 and methods[arm].keys() == baseline.keys(), "Wrong roster")
    for rs in methods.values():
        for row in rs.values():
            score = row["score"]
            checked(row["actor_status"] == "OK" and sha(row["answer"]) == row["answer_sha256"]
                    and len(score["decisions"]) == 5 and 1 <= score["task_completeness"] <= 5,
                    "Unbound delivery or incomplete grade")
    parent = READ(review.BASE / "private/SETTLED.json")
    freeze = READ(review.BASE / "private/FROZEN.json")
    gate = gate_scores(baseline.keys())
    has = {u for u, (w, _, p) in inputs.items() if p["task_expert"] is not None}
    checked(len(has) == 20 and len(baseline) == 31, "Unexpected plan support")
    wires = {(u, mode): w for u in has for mode, w in variants(inputs[u][0], inputs[u][2])}
    summaries = {name: summarize(us, methods, gate, baseline) for name, us in
                 (("present", has), ("absent", baseline.keys() - has), ("all", baseline.keys()))}
    hits, n = matched_requests(wires, baseline, reg["service"])
    result = {"panel":"31 exposed BenchPreS development letters", "strata":summaries,
              "study_families":list(STUDIES), "indexed_stages":n, "new_cloud_requests":0,
              "replay":reuse_summary(wires, hits, has, parent["traces"], freeze["cards"], methods)}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
