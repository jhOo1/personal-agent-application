"""Reproduce the four-arm comparison using anonymous task-level scores."""
import json
from collections import Counter
from pathlib import Path

report = json.loads(Path(__file__).with_name("RESULTS.json").read_bytes())
groups = report["anonymous_profiles"]
rows = [row for g in groups for row in g]
common = [row for row in rows if all(row.values())]
assert len(rows) == report["assigned"] and len(common) == report["common"]
fields = ["aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness","joint"]
for arm, totals in report["totals"].items():
    for i, field in enumerate(fields):
        assert sum(row[arm][i] for row in common) == totals[field]
    for row in common:
        a, na, m, nm, comp, joint = row[arm]
        assert joint == int(a == na and m == 0 and comp == 5)
diff = lambda r: r["WITHDRAW"][-1] - r["EMPTY"][-1]
assert dict(Counter(str(diff(r)) for r in common)) == report["selected_minus_empty"]
assert sorted(sum(diff(r) for r in g if all(r.values())) for g in groups) == report["profile_net"]
bounds = [0, 0]
for row in rows:
    selected, empty = row["WITHDRAW"], row["EMPTY"]
    bounds[0] += (selected[-1] if selected else 0) - (empty[-1] if empty else 1)
    bounds[1] += (selected[-1] if selected else 1) - (empty[-1] if empty else 0)
assert bounds == report["all_assigned_difference_bounds"]
print("Verified matched joint passes and component grades on", len(common), "letters.")
