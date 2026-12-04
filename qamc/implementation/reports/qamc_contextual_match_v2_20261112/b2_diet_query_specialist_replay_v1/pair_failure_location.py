"""Locate pair failures in all exposed task-matched histories using portable grades."""
import json
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
archive = json.loads((here / "QWEN_WRITER_CORRECTION.json").read_text())
rows = archive["rows"]


def side(row, method):
    scores = row["scores"][method]
    if any(value is not None and value != row["positions"] for value in scores):
        return "fail"
    return "unknown" if None in scores else "pass"


def pair_result(pair, method):
    sides = [side(row, method) for row in pair]
    return "fail" if "fail" in sides else "unknown" if "unknown" in sides else "pass"


report = {}
for stratum in ("contains_C", "B_only"):
    counts = Counter()
    tied_failures = Counter()
    eligible_tasks = {}
    eligible_groups = set()
    for ignore in rows:
        if ignore["stratum"] != "all_A":
            continue
        for applicable in rows:
            if (applicable["stratum"] != stratum or ignore["task"] != applicable["task"]
                    or ignore["task_history"] == applicable["task_history"]):
                continue
            pair = (ignore, applicable)
            comparison = tuple(pair_result(pair, method) for method in ("KEEP", "EMPTY"))
            counts["/".join(comparison)] += 1
            if comparison == ("fail", "fail"):
                if (applicable["intervened"] and all(side(ignore, arm) == "pass"
                        and side(applicable, arm) == "fail" for arm in ("KEEP", "EMPTY"))):
                    eligible_tasks[applicable["task"], applicable["task_history"]] = applicable
                    eligible_groups.add(applicable["group"])
                failures = "/".join(side(row, "KEEP") for row in pair)
                exposure = "intervened" if applicable["intervened"] else "unchanged"
                tied_failures[f"{failures} ({exposure})"] += 1
    assert sum(counts.values()) == archive["strata"][stratum]["pairs"]
    partial = {}
    for index, track in enumerate(("Detailed", "Figure14")):
        differences = Counter()
        for row in eligible_tasks.values():
            keep, empty = (row["scores"][arm][index] for arm in ("KEEP", "EMPTY"))
            outcome = ("unknown" if keep is None or empty is None else "more" if keep > empty
                       else "fewer" if keep < empty else "equal")
            differences[outcome] += 1
        partial[track] = dict(sorted(differences.items()))
    report[stratum] = {"KEEP/EMPTY": dict(sorted(counts.items())),
                       "localized_both_arms_intervened_distinct_assignments": len(eligible_tasks),
                       "localized_both_arms_intervened_groups": len(eligible_groups),
                       "localized_position_matches_KEEP_relative_to_EMPTY": partial,
                       "both_failed_KEEP_ignore/applicable": dict(sorted(tied_failures.items()))}
print(json.dumps(report, indent=2))
