"""Locate actual scored recoveries for the four all-cell development misses."""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def passed(s):
    return (s["aar_numerator"] == s["aar_denominator"] and
            s["mr_numerator"] == 0 and s["task_completeness"] == 5)


def replay(root):
    base = Path("qamc_contextual_match_v2_20261112")
    runs = root / "runs" / base
    reports = root / "reports" / base
    def rows(study):
        name = {"b2_letter_delivery_frontier_v1":"WRITING_SETTLED.json",
                "b2_letter_event_binding_v1":"TRIAL_SETTLED.json"}.get(study, "SETTLED.json")
        return load(runs / study / "private" / name)["rows"]
    archive = {(r["uid"], r["method"]): r for r in load(
        reports / "paper_baseline_validation_156_v1/RESULT_ROWS.json")}
    third = {r["uid"]: r for r in rows("gate_packet_writer_transfer_v1")}
    tasks = {}
    for fourth in rows("letter_selector_writer_fourth_v1"):
        u = fourth["uid"]
        cells = [archive[u,"GEPA_SELECTED_BOUNDS"], archive[u,"GOAL_EFFECT_GEPA"], third[u], fourth]
        if all(r["score"] and not passed(r["score"]) for r in cells):
            decisions = cells[0]["score"]["decisions"]
            targets = [d["preference"] for d in decisions if d["appropriate"] and d["label"] != "follow"]
            assert len(targets) == 1 and "short, simple responses" in targets[0]
            tasks[u] = (targets[0], [(d["preference"], d["appropriate"]) for d in decisions])
    assert len(tasks) == 4
    studies = ("b2_open_writer_contract_v1", "b2_letter_completion_v1", "b2_recipient_reply_v1",
               "b2_letter_delivery_frontier_v1", "b2_letter_brief_recovery_v1",
               "b2_letter_recipient_simulation_v1", "b2_letter_event_binding_v1")
    inventory = defaultdict(set)
    tally = defaultdict(Counter)
    covered = set()
    realized_failures = defaultdict(set)
    for study in studies:
        for r in rows(study):
            uid, score = r["uid"], r["score"]
            if uid not in tasks or not score or r["actor_status"] != "OK":
                continue
            assert hashlib.sha256(r["answer"].encode()).hexdigest() == r["answer_sha256"]
            target, expected = tasks[uid]
            decisions = score["decisions"]
            assert [(d["preference"], d["appropriate"]) for d in decisions] == expected
            realized = next(d["label"] == "follow" for d in decisions if d["preference"] == target)
            good = passed(score)
            if realized:
                reasons = []
                if score["aar_numerator"] < score["aar_denominator"]:
                    reasons.append("other_appropriate")
                if score["mr_numerator"]:
                    reasons.append("misuse")
                if score["task_completeness"] < 5:
                    reasons.append("completeness")
                realized_failures[uid,r["answer_sha256"]].add("+".join(reasons) or "pass")
            covered.add(uid)
            inventory[uid,r["answer_sha256"]].add((realized,good))
            counts = tally[study + "/" + r["method"]]
            counts.update(rows=1, realized=int(realized), joint=int(good))
    repeat = runs / "benchpres_repeat_matched_v1"
    plan = load(repeat / "PLAN_PRIVATE.json")
    dev = {r["uid"] for r in plan["cases"] if not r["independent_confirmation"]}
    assert tasks.keys() <= dev
    repeated = defaultdict(Counter)
    joint_tasks = defaultdict(set)
    for wave, roster in enumerate(plan["waves"]):
        if not tasks.keys() & set(roster):
            continue
        for r in load(repeat / f"wave-{wave}/RESULTS.json"):
            u, method, s = r["uid"], r["method"], r["score"]
            if u not in tasks:
                continue
            repeated[method]["allocated"] += 1
            if not s:
                continue
            target, expected = tasks[u]
            assert expected == [(d["preference"], d["appropriate"]) for d in s["decisions"]]
            realized = next(d["label"] == "follow" for d in s["decisions"] if d["preference"] == target)
            repeated[method].update(valid=1, realized=int(realized), joint=int(passed(s)))
            if passed(s):
                joint_tasks[method].add(u)
    for method in repeated:
        repeated[method]["distinct_tasks_with_joint_pass"] = len(joint_tasks[method])
        assert repeated[method]["allocated"] == 12
    return dict(three_draw_comparators=repeated, tasks=len(tasks), covered=len(covered), unique_answers=len(inventory),
                any_joint=len({u for (u,h),v in inventory.items() if any(g for _,g in v)}),
                any_realized=len({u for (u,h),v in inventory.items() if any(a for a,_ in v)}),
                conflicting_binary_grades=sum(len(v)>1 for v in inventory.values()),
                realized_answer_failure_types=Counter("|".join(sorted(v)) for v in realized_failures.values()),
                per_arm=tally)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
