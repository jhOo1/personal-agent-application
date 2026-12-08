"""Reconstruct comparisons with archived flat Rubric and QAMC."""
from collections import Counter
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
METHODS = {"qamc_partition": ("qamc", "partition"), "partition_flat": ("partition", "flat")}


def comparison(observed):
    paired = Counter()
    earlier, later = Counter(), Counter()
    for joint, count in observed.items():
        left, right = joint.split("/")
        assert {left, right} <= {"pass", "fail", "unknown"}
        assert type(count) is int and count > 0
        earlier[left] += count
        later[right] += count
        known = "unknown" not in (left, right)
        paired.update(
            assigned=count,
            jointly_resolved=count * known,
            wins=count * (known and left == "pass" and right == "fail"),
            losses=count * (known and left == "fail" and right == "pass"),
            ties=count * (known and left == right),
            lower=count * ((left == "pass") - (right != "fail")),
            upper=count * ((left != "fail") - (right == "pass")),
        )
    return paired, earlier, later


def replay(report):
    result = {}
    for track, row in report["tracks"].items():
        output = {}
        for name, (left, right) in METHODS.items():
            counts, left_totals, right_totals = comparison(row[name])
            assert left_totals == row[left] and right_totals == row[right]
            output[name] = counts
        result[track] = output
    return result


if __name__ == "__main__":
    report = json.loads((HERE / "RESULT.json").read_bytes())
    print(json.dumps(replay(report), indent=2, sort_keys=True))
