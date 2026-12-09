"""Find the best possible primary result from resolving grounding alone."""

import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path

from model_blind_readout import load_model_review
from settle import comparison, consensus, endpoints, read


def load_primary(frozen, run):
    key = read(frozen / "custodian-key.json")
    _, cases, left, _ = load_model_review(frozen, run, 1, key)
    _, _, right, _ = load_model_review(frozen, run, 2, key)
    control = "THREE"
    baseline = {}
    unresolved = {}
    for case, row in cases.items():
        groups = defaultdict(list)
        for arm, identity in row["draft_classes"].items():
            groups[identity].append(arm)
        for arms in groups.values():
            primary = tuple(arm for arm in arms if arm in ("WITHDRAW", control))
            if not primary:
                continue
            combined = consensus([ratings[case, arm] for ratings in (left, right) for arm in arms])
            for arm in primary:
                baseline[case, arm] = endpoints(combined, row["appropriate"])
            if combined[-1] is None:
                unresolved[case, primary] = tuple(endpoints((*combined[:-1], value), row["appropriate"])
                                                    for value in (False, True))

    return cases, baseline, unresolved


def evaluate(frozen, run, resolved=None):
    cases, baseline, unresolved = load_primary(frozen, run)
    resolved = {} if resolved is None else resolved
    if not resolved.keys() <= unresolved.keys() or any(type(value) is not bool for value in resolved.values()):
        raise ValueError("Only unresolved grounding judgments can be set")
    remaining = {key: options for key, options in unresolved.items() if key not in resolved}
    for (case, arms), value in resolved.items():
        for arm in arms:
            baseline[case, arm] = unresolved[case, arms][value]
    control = "THREE"
    completion = comparison(baseline, cases, control, "complete")["assigned_net_bounds"]
    thresholds = Counter()
    values = defaultdict(Counter)
    for selection in product((0, 1), repeat=len(remaining)):
        outcomes = baseline.copy()
        for ((case, arms), alternative), chosen in zip(remaining.items(), selection, strict=True):
            for arm in arms:
                outcomes[case, arm] = alternative[chosen]
        joint = comparison(outcomes, cases, control, "joint")
        applicable = comparison(outcomes, cases, control, "joint", require_applicable=True)
        grounding = comparison(outcomes, cases, control, "grounded")
        tally = {
            "joint_common": joint["counts"].get("common", 0),
            "distinct_joint_common": joint["counts"].get("distinct_common", 0),
            "joint_lower_net": joint["assigned_net_bounds"][0],
            "applicable_joint_lower_net": applicable["assigned_net_bounds"][0],
            "positive_profiles": joint["positive_profiles"],
            "grounding_lower_net": grounding["assigned_net_bounds"][0],
        }
        for name, value in tally.items():
            values[name][value] += 1
        checks = dict(
            enough_joint=tally["joint_common"] >= 24,
            positive_joint=tally["joint_lower_net"] > 0,
            positive_applicable=tally["applicable_joint_lower_net"] > 0,
            broad_enough=tally["positive_profiles"] >= 3,
            grounding_protected=tally["grounding_lower_net"] >= 0,
            complete_protected=completion[0] >= 0,
        )
        thresholds.update(name for name, passes in checks.items() if passes)
        thresholds["all"] += int(all(checks.values()))
    result = {
        "analysis": "post_settlement_arithmetic_only",
        "letters": len(cases),
        "fixed_completion_bounds": completion,
        "variable_grounding_draft_groups": len(remaining),
        "variable_grounding_distinct_draft_groups": sum(len(arms) == 1 for _, arms in remaining),
        "possible_binary_assignments": 2 ** len(remaining),
        "assignments_passing": dict(thresholds),
        "sharp_ranges": {name: [min(options), max(options)] for name, options in values.items()},
    }
    if resolved:
        result["grounding_groups_constrained_for_sensitivity"] = len(resolved)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.frozen, args.run), indent=2, sort_keys=True))
