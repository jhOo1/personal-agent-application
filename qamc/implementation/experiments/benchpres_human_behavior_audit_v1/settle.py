"""Reconcile blind review exports without changing any benchmark grades."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path


CONTROLS = ("THREE", "FULL", "EMPTY")
ALLOWED = ("", "yes", "no", "unclear")


def read(path):
    return json.loads(path.read_bytes())


def decode(key, export):
    case_map = key.get(export["token"])
    if case_map is None:
        raise ValueError("Review file belongs to a different packet")
    submitted = export["votes"]
    decoded = {}
    valid_slots = {f"{case}/{label}": (case, arm)
                   for case, payload in case_map.items() for label, arm in payload["arms"].items()}
    if not submitted.keys() <= valid_slots.keys():
        raise ValueError("Unexpected review slot")
    for slot, (case, arm) in valid_slots.items():
        capacity = len(case_map[case]["appropriate"]) + 2
        values = submitted.get(slot, [""] * capacity)
        if not isinstance(values, list) or len(values) != capacity or any(v not in ALLOWED for v in values):
            raise ValueError("Unexpected review judgments")
        decoded[case, arm] = tuple(True if v == "yes" else False if v == "no" else None for v in values)
    return case_map, decoded


def combined(criteria):
    if False in criteria:
        return False
    if None in criteria:
        return None
    return True


def endpoints(row, flags):
    # The reviewer judges use blind to appropriateness. The offline key sets
    # which realized expressions fulfill vs. violate the task.
    expression = tuple(value == expected if value is not None else None
                       for value, expected in zip(row[:-2], flags, strict=True))
    complete, grounded = row[-2:]
    return {"joint": combined((*expression, complete, grounded)),
            "complete": complete, "grounded": grounded}


def comparison(values, case_map, control, name, require_applicable=False):
    totals = Counter()
    profiles = defaultdict(Counter)
    lower, upper = 0, 0
    for case, row in case_map.items():
        if require_applicable and not any(row["appropriate"]):
            continue
        treatment, reference = (values[case, arm][name] for arm in ("WITHDRAW", control))
        p = profiles[row["profile"]]
        totals.update(assigned=1, treatment_unknown=int(treatment is None), control_unknown=int(reference is None))
        lower += int(treatment is True) - int(reference is not False)
        upper += int(treatment is not False) - int(reference is True)
        if treatment is None or reference is None:
            continue
        step = int(treatment) - int(reference)
        totals.update(common=1, treatment=int(treatment), control=int(reference),
                      wins=int(step > 0), ties=int(step == 0), losses=int(step < 0))
        p.update(common=1, net=step)
    return {"counts": dict(totals), "assigned_net_bounds": [lower, upper],
            "net_by_profile": [dict(p) for p in sorted(profiles.values(), key=lambda row: (row["net"], row["common"]))],
            "positive_profiles": sum(p["net"] > 0 for p in profiles.values())}


def evaluate(case_map, raw):
    scores = {(case, arm): endpoints(values, case_map[case]["appropriate"])
              for (case, arm), values in raw.items()}
    return {arm: {**{name: comparison(scores, case_map, arm, name) for name in ("joint", "complete", "grounded")},
                  "joint_applicable_only": comparison(scores, case_map, arm, "joint", require_applicable=True)}
            for arm in CONTROLS}


def analyze(key, exports):
    if len(exports) != 2 or exports[0]["token"] == exports[1]["token"]:
        raise ValueError("Two separately issued review forms are required")
    (left_map, left), (right_map, right) = (decode(key, row) for row in exports)
    def design(meta):
        return {case: (row["profile"], row["appropriate"], set(row["arms"].values()))
                for case, row in meta.items()}
    if design(left_map) != design(right_map) or left.keys() != right.keys():
        raise ValueError("Reviewers received unequal materials")
    agreement = {k: tuple(a if a == b else None for a, b in zip(left[k], right[k], strict=True)) for k in left}
    primary = evaluate(left_map, agreement)
    agreed_pair = primary["THREE"]
    robust_joint = (agreed_pair["joint"]["assigned_net_bounds"][0] > 0
                    and agreed_pair["joint"]["counts"].get("common", 0) >= 24
                    and agreed_pair["joint"]["positive_profiles"] >= 3
                    and agreed_pair["joint_applicable_only"]["assigned_net_bounds"][0] > 0)
    protected = all(agreed_pair[name]["assigned_net_bounds"][0] >= 0 for name in ("complete", "grounded"))
    return {"by_reviewer": [evaluate(left_map, left), evaluate(right_map, right)],
            "consensus": primary, "raises_evidence_threshold": robust_joint and protected}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("custodian_key", type=Path)
    parser.add_argument("review_files", nargs=2, type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(read(args.custodian_key), [read(path) for path in args.review_files]),
                     indent=2, sort_keys=True))
