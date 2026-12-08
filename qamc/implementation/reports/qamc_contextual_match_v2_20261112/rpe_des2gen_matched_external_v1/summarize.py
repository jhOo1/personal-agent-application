"""Compute paired rows and all-assigned bounds without imputing missing grades."""

import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
role_bounds = run_path(str(HERE.parent / "rpe_memadapter_fresh_external_v1/summarize.py"))["difference_bounds"]


def summarize(rows):
    result = {}
    for track in ("DetailedJudge", "Figure14Judge"):
        result[track] = {}
        for scope in ("all", *sorted({row["stratum"] for row in rows})):
            assigned = [row for row in rows if scope == "all" or scope == row["stratum"]]
            for index, reference in ((0, "QAMC"), (1, "RP")):
                difference = []
                prior, external, positions, exact_prior, exact_external = 0, 0, 0, 0, 0
                low, high = 0, 0
                for row in assigned:
                    n = row["positions"]
                    left, right = row["scores"][track][index], row["scores"][track][2]
                    assert type(left) is int and 0 <= left <= n
                    if right is None:
                        low += left - n
                        high += left
                        continue
                    assert type(right) is int and 0 <= right <= n
                    positions += n
                    prior += left
                    external += right
                    exact_prior += left == n
                    exact_external += right == n
                    difference.append(left - right)
                    low += left - right
                    high += left - right
                result[track].setdefault(scope, {})[reference] = dict(
                    assigned=len(assigned), assigned_positions=sum(row["positions"] for row in assigned),
                    paired=len(difference), positions=positions, match=[prior, external],
                    whole_task=[exact_prior, exact_external],
                    wins=sum(diff > 0 for diff in difference), losses=sum(diff < 0 for diff in difference),
                    ties=sum(diff == 0 for diff in difference), missing_difference_bounds=[low, high])
        result[track]["role_bounds"] = {role: role_bounds(rows, track, 0, 2, role)
                                        for role in ("A", "B", "C", "BC")}
    return result


if __name__ == "__main__":
    data = json.loads((HERE / "RESULTS.json").read_bytes())
    print(json.dumps(summarize(data["rows"]), indent=2))
