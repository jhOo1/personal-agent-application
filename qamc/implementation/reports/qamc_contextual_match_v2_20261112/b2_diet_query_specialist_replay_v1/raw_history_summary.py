"""Report paired comparisons while retaining unresolved grades."""
import json
from collections import Counter
from pathlib import Path

data = json.loads(Path(__file__).with_name("RAW_HISTORY_RESULTS.json").read_text())
rows = data["rows"]
assert len(rows) == 12


def outcome(values, positions):
    if any(v is not None and v != positions for v in values):
        return "fail"
    return "unknown" if None in values else "pass"


print("KEEP / RAW", Counter((outcome(r["KEEP"],r["n"]),outcome(r["RAW"],r["n"])) for r in rows))
for track, label in enumerate(("Detailed","Figure14")):
    valid = [r for r in rows if None not in (r["KEEP"][track], r["RAW"][track])]
    print(label, {arm:sum(r[arm][track] for r in valid) for arm in ("KEEP","RAW")},
          "positions",sum(r["n"] for r in valid),"tasks",len(valid))
