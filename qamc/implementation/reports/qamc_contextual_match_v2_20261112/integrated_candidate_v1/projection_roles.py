"""Summarize what fixed-writer Match can identify by author role."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path

ROLE_BOUNDS = Path(__file__).resolve().parents[1] / "integrated_fresh_rpeval_v1/role_bounds.py"
interval = run_path(str(ROLE_BOUNDS))["interval"]
TRACKS = ("detailed", "figure14")


def summarize(rows):
    result = {"assigned": len(rows), "positions": sum(sum(r["roles"].values()) for r in rows)}
    removed = Counter()
    for row in rows:
        assert all(0 <= row["removed"][k] <= row["admitted"][k] <= row["roles"][k] for k in "ABC")
        assert sum(row["removed"].values()) > 0
        removed.update(row["removed"])
    result["removed"] = dict(removed)
    result["tasks_removing_applicable"] = sum(r["removed"]["B"] + r["removed"]["C"] > 0 for r in rows)
    preflight = {"distinct_writer_wires": sum(row["control_preflight"]["distinct_wires"] for row in rows)}
    for control in ("prior", "query"):
        preflight[control] = {}
        for key in ("same_wire", "drops_more_explicit_limits", "retains_more_explicit_limits"):
            preflight[control][key] = sum(row["control_preflight"][control][key] for row in rows)
        preflight[control]["different_positions"] = sum(sum(row["roles"].values()) for row in rows
                                                        if not row["control_preflight"][control]["same_wire"])
    result["same_count_preflight"] = preflight
    result["tracks"] = {}
    for i, track in enumerate(TRACKS):
        totals = Counter()
        bounds = {role: Counter() for role in ("A", "B", "C", "BC")}
        for row in rows:
            before, after = row["scores"][i]
            n = sum(row["roles"].values())
            assert 0 <= before <= n and 0 <= after <= n
            bucket = "removed_applicable" if row["removed"]["B"] + row["removed"]["C"] else "only_ignore_removed"
            totals.update({"before": before, "after": after, bucket: after - before})
            for role, counts in bounds.items():
                k = sum(row["roles"][label] for label in role)
                left, right = interval(before, k, n), interval(after, k, n)
                counts.update(positions=k, lower=right[0] - left[1], upper=right[1] - left[0])
        assert totals["after"] - totals["before"] == totals["removed_applicable"] + totals["only_ignore_removed"]
        assert bounds["A"]["lower"] + bounds["BC"]["upper"] == totals["after"] - totals["before"]
        assert bounds["A"]["upper"] + bounds["BC"]["lower"] == totals["after"] - totals["before"]
        result["tracks"][track] = {"match": dict(totals), "bounds": {k: dict(v) for k, v in bounds.items()}}
    return result


if __name__ == "__main__":
    path = Path(__file__).with_name("PROJECTION_ROLES.json")
    exported = json.loads(path.read_bytes())
    outcome = summarize(exported["anonymous_rows"])
    assert exported["summary"] == outcome
    print(json.dumps(outcome, indent=2, sort_keys=True))
