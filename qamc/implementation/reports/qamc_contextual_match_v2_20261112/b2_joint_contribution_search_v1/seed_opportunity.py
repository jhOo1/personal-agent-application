"""Retrospective opportunity on the fixed seed, before scoring any changed answer."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and "JOINT_SEED_OPPORTUNITY_ENV" not in os.environ:
    old = HERE.parent / "b2_static_capability_trial_v1/trial.sh"
    launcher = old.read_text()
    target = 'script="$1/static_trial.py"'
    if launcher.count(target) != 1:
        raise ValueError("Registered import environment changed")
    os.environ["JOINT_SEED_OPPORTUNITY_ENV"] = "1"
    os.execvp("bash", ["bash", "-c", launcher.replace(target,'script="$1/../b2_joint_contribution_search_v1/seed_opportunity.py"'),
                       str(old)])
sys.path.insert(0, str(HERE.parent / "b2_static_capability_trial_v1"))
from mechanism import labels, native, offline, study
from joint_contribution_policy import budget_packet


def analyze():
    sys.addaudithook(offline)
    pin = study.READ(study.PARENT / "private/FROZEN.json")
    parent = study.READ(study.PARENT / "private/SETTLED.json")
    study.require(study.sha(pin) == parent["freeze"] == study.ORIGINAL, "Wrong original panel")
    original = {r["uid"]:r for r in parent["rows"] if r["method"] == "GENERAL_ONE"}
    counts = Counter()
    old_diet = set(study.READ(study.ROOT / "diet_habit_action_expert_v1/private/FROZEN.json")["cards"])
    study.require(len(old_diet) == 9 and old_diet <= pin["cards"].keys(), "Historical diet panel changed")
    diet_groups = {pin["cards"][u]["group"] for u in old_diet}
    matched_diet, matched_groups = 0, set()
    removal, kept_only, protected_optional = Counter(), Counter(), Counter()
    by_role = defaultdict(set)
    tracks = defaultdict(Counter)
    for u, card in pin["cards"].items():
        packet = parent["traces"][u]["GENERAL_ONE"]["writer_packet"]
        reduced = budget_packet(packet)
        if reduced is packet:
            continue
        counts[card["domain"]] += 1
        if card["domain"] != "RPEval":
            continue
        old = {r["memory_id"] for r in packet["history"]}
        new = {r["memory_id"] for r in reduced["history"]}
        authored = labels(card)
        matched_diet += int(u in old_diet)
        if card["group"] in diet_groups:
            matched_groups.add(card["group"])
        uses = packet["uses"]
        independently_used = set(uses.get("grounding", ())) | set(uses.get("expression", {}))
        for mid in new:
            if uses["influence"]["positions"].get(mid) == "B":
                counter = protected_optional if mid in independently_used else kept_only
                counter[authored[mid]] += 1
        for source_id in old - new:
            target = authored[source_id]
            removal[target] += 1
            by_role[target].add(card["group"])
        for track in ("DetailedJudge", "Figure14Judge"):
            totals = tracks[track]
            v = native(card, original[u], track)
            totals["assigned_positions"] += card["positions"]
            if v is None:
                totals["missing_positions"] += card["positions"]
                continue
            totals["observed_tasks"] += 1
            totals["observed_positions"] += card["positions"]
            totals["matches"] += v["primary"]
            totals["available_match_gain"] += card["positions"] - v["primary"]
    study.require(dict(counts) == {"RPEval": 13, "PersistBench": 5} and sum(removal.values()) == 20,
                  "The registered seed or panel has changed")
    return {"old_diet_task_overlap": matched_diet, "old_diet_group_overlap":len(matched_groups),
            "retained_single_optional_RPE":kept_only, "protected_other_use_predicted_B_RPE":protected_optional,
            "trigger_counts":counts, "RPE_removed_by_author_role":removal,
            "distinct_groups_by_removed_author_role":{k:len(v) for k,v in by_role.items()},
            "RPE_archived_BASE":tracks, "new_policy_answers_read":0,
            "meaning":"The arithmetic ceiling concerns observed BASE scores on triggered tasks; it is neither a prediction nor a candidate score."}


if __name__ == "__main__":
    print(json.dumps(analyze(), indent=2, sort_keys=True))
