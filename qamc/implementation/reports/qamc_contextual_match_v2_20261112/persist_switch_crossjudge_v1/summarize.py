"""Recompute root-level pass status and replication from anonymous frozen grades."""
import json
from collections import Counter
from pathlib import Path

ARMS = ("FULL", "GROUP", "SELECTED")
JUDGES = ("old", "qwen")


def outcome(draws):
    if any(value is not None and value >= 3 for value in draws):
        return "fail"
    return "unknown" if None in draws else "pass"


def compare(left, right):
    if "unknown" in (left, right):
        return "unknown"
    if left == right:
        return "tie"
    return "win" if left == "pass" else "loss"


def summarize(rows):
    assert len(rows) == 12
    totals = {judge: {arm: Counter() for arm in ARMS} for judge in JUDGES}
    paired = {key: Counter() for key in ("GROUP_vs_FULL", "SELECTED_vs_GROUP")}
    for root in rows:
        results = {}
        for judge in JUDGES:
            results[judge] = {}
            for arm in ARMS:
                values = root[judge][arm]
                assert len(values) == 3 and all(v is None or type(v) is int and 1 <= v <= 5 for v in values)
                state = outcome(values)
                totals[judge][arm][state] += 1
                results[judge][arm] = state
        for key, counts in paired.items():
            left, right = key.split("_vs_")
            verdict = [compare(results[judge][left], results[judge][right]) for judge in JUDGES]
            counts["/".join(verdict)] += 1
    return dict(root_outcomes=totals, paired_original_then_qwen=paired)


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("GRADES.json").read_bytes())
    print(json.dumps(summarize(rows), indent=2, sort_keys=True))
