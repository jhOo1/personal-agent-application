"""Replay public SimBench v1.2 scope labels and fixed-target score comparisons."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

REVISION = "1fb92aaae82972ee0b989224f76af44388dbbbc5"
ARMS = {
    "flat": "Flat_new",
    "structured_full": "Sim_new(full)",
    "grounded_full": "Sim+G_new(full)",
    "selector": "llm_select",
    "grounded_selector": "simg_llm",
    "profile_oracle": "cstar_oracle__ext_final",
    "grounded_oracle": "simg_oracle__ext_final",
}


def read(path):
    return json.loads(path.read_bytes())


def compare(grades, ids):
    result = {}
    control = grades[ARMS["grounded_full"]]["cstar"]
    for arm, name in ARMS.items():
        values = grades[name]["cstar"]
        comparable = sorted(ids & values.keys() & control.keys())
        differences = [values[uid] - control[uid] for uid in comparable]
        result[arm] = {
            "common": len(comparable),
            "mean": round(sum(values[uid] for uid in comparable) / len(comparable), 6),
            "wins_losses_ties_vs_grounded_full": [
                sum(x > 0 for x in differences),
                sum(x < 0 for x in differences),
                sum(x == 0 for x in differences),
            ],
            "subperfect": sum(values[uid] < 1 for uid in comparable),
        }
    return result


def audit(root):
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    assert revision == REVISION
    profiles = {}
    for path in sorted((root / "data/simbench/users").glob("user_*.json")):
        facets = read(path)
        constraints = {
            (facet["sim_id"], c["constraint_id"]): c["severity"]
            for facet in facets for c in facet.get("constraints", [])
        }
        for facet in facets:
            assert facet["sim_id"] not in profiles
            profiles[facet["sim_id"]] = path.stem, constraints
    task_dir = root / "data/simbench_v1.2/tasks"
    tasks = {task["task_id"]: task for task in map(read, task_dir.glob("task_*.json"))}
    assert len(tasks) == 59
    gold = defaultdict(set)
    gold_file = root / "annotation/v1.2/cstar_v1.2.json"
    for uid, facet, constraint in read(gold_file)["cstar"]:
        gold[uid].add((facet, constraint))
    assert len(gold) == 58 and sum(map(len, gold.values())) == 197
    new = set(read(task_dir.parent / "new_tasks_intended_sims.json")["tasks"])
    assert len(new) == 24 and new <= tasks.keys()
    counts = Counter()
    user_sizes = Counter()
    labels = defaultdict(set)
    mixed = set()
    for uid, task in tasks.items():
        indicated = task["active_sims"]
        user, constraints = profiles[indicated[0]]
        assert all(profiles[facet][0] == user for facet in indicated)
        applicable = gold[uid]
        assert applicable <= constraints.keys()
        for fact in constraints:
            labels[user, fact].add(fact in applicable)
        user_sizes[user] += 1
        counts["hard_target_units"] += sum(constraints[fact] == "hard" for fact in applicable)
        relevant_facets = {f for f, _ in applicable}
        profile_facets = {f for f, _ in constraints}
        counts["author_active_sims_omit_target_facet"] += bool(relevant_facets - set(indicated))
        counts["required_and_other_constraint"] += bool(applicable and constraints.keys() - applicable)
        if applicable and profile_facets - relevant_facets:
            mixed.add(uid)
        if uid in new:
            counts["extension_required_and_other_constraint"] += bool(
                applicable and constraints.keys() - applicable
            )
    counts["required_and_no_target_facet"] = len(mixed)
    counts["extension_required_and_no_target_facet"] = len(mixed & new)
    counts["profile_constraints_with_within_user_relevance_flip"] = sum(
        len(states) == 2 for states in labels.values()
    )
    counts["profile_constraints"] = len(labels)
    assert len(user_sizes) == 9 and counts["hard_target_units"] == 166

    results = {}
    records = root / "experiments/v1.2/records/main"
    fixed_target = {uid for uid, facts in gold.items() if facts}
    judge_tables = {}
    for judge in ("gpt-4o", "claude"):
        grades = read(records / f"scores_{judge}__ext_final.json")
        judge_tables[judge] = grades
        results[judge] = {
            "all_target_tasks": compare(grades, fixed_target),
            "partial_facet_tasks": compare(grades, mixed),
        }

    def positive_in_both(arm):
        challenger = ARMS[arm]
        control = ARMS["grounded_full"]
        return sum(
            all(table[challenger]["cstar"][uid] > table[control]["cstar"][uid]
                for table in judge_tables.values())
            for uid in fixed_target
        )

    return {
        "author_revision": revision,
        "cstar_sha256": hashlib.sha256(gold_file.read_bytes()).hexdigest(),
        "tasks": len(tasks),
        "target_origins": len(user_sizes),
        "extension_tasks": len(new),
        "target_counts": dict(counts),
        "fixed_target_archived_scores": results,
        "wins_under_both_judges_vs_grounded_full": {
            arm: positive_in_both(arm) for arm in ("grounded_oracle", "grounded_selector")
        },
        "new_inference_requests": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    print(json.dumps(audit(parser.parse_args().author_checkout), indent=2, sort_keys=True))
