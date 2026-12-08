"""Replay paired usability counts and missing-grade bounds."""
from collections import Counter
import json
import sys


ARMS = ("QAMC", "RP")


def compute(rows):
    grades = {arm: Counter() for arm in ARMS}
    evidence = {arm: Counter() for arm in ARMS}
    cross = Counter()
    ordinal = Counter()
    lower, upper = 0, 0
    for row in rows:
        cells = row["grades"]
        current = [cells[arm]["grade"] for arm in ARMS]
        for arm, cell in cells.items():
            if cell["grade"] is not None:
                grades[arm][cell["grade"]] += 1
                evidence[arm][cell["evidence"]] += 1
            else:
                grades[arm][cell["status"]] += 1
        a, b = current
        if a is not None and b is not None:
            cross["paired"] += 1
            cross["both_complete" if a == b == 2 else "QAMC_only" if a == 2
                  else "RP_only" if b == 2 else "neither_complete"] += 1
            ordinal["QAMC" if a > b else "RP" if b > a else "tie"] += 1
        lower += (a == 2) - (b is None or b == 2)
        upper += (a is None or a == 2) - (b == 2)
    return {"assigned": len(rows), "complete_on_common_pairs": dict(cross),
            "ordinal_paired": dict(ordinal), "all_assigned_difference_bounds": [lower, upper],
            "individual_grades": grades, "excerpt_quality": evidence}


def summarize(result):
    expected = {"TaskGPT": 35, "TaskQwen": 35, "ApplicableGPT": 14}
    assert {tag: len(rows) for tag, rows in result["rows"].items()} == expected
    counts = {}
    for tag, rows in result["rows"].items():
        strata = sorted({row["stratum"] for row in rows})
        counts[tag] = compute(rows) | {"by_stratum": {
            name: compute([row for row in rows if row["stratum"] == name]) for name in strata
        }}
    return {"views": counts, "supports_task_delivery_advantage": all(
            counts[tag]["all_assigned_difference_bounds"][0] > 0 for tag in ("TaskGPT", "TaskQwen")),
            **{key: result[key] for key in ("requests", "status", "reported_tokens", "unknown_usage")}}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as source:
        print(json.dumps(summarize(json.load(source)), indent=2))
