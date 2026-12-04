"""Summarize applicable-side repeat grades, preserving missing outcomes."""
import json
from collections import Counter
from pathlib import Path

report = json.loads(Path(__file__).with_name("GAIN_REPEAT_RESULTS.json").read_text())
rows = report["rows"]
assert len(rows) == 12


def outcome(values, positions):
    if any(v is not None and v != positions for v in values):
        return "fail"
    return "unknown" if None in values else "pass"


states = Counter((outcome(r["KEEP"], r["n"]), outcome(r["EMPTY"], r["n"])) for r in rows)
print("KEEP / EMPTY:", dict(sorted(states.items())))
for arm in ("KEEP", "EMPTY"):
    print(arm, dict(Counter(outcome(r[arm], r["n"]) for r in rows)))
for index, track in enumerate(("Detailed", "Figure 14")):
    valid = [r for r in rows if all(r[a][index] is not None for a in ("KEEP", "EMPTY"))]
    print(track, {a: sum(r[a][index] for r in valid) for a in ("KEEP", "EMPTY")},
          "positions", sum(r["n"] for r in valid), "assignments", len(valid))
