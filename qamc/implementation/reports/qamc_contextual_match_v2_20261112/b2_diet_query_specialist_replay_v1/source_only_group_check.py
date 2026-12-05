"""Recompute leave-one-source-out changes in whole-answer severity."""
import json
from collections import defaultdict
from pathlib import Path

rows = json.loads(Path(__file__).with_name("SOURCE_ONLY_ROWS.json").read_text())
assert rows["order"] == ["RAW", "KEEP", "EMPTY"]
for field in ("OPB", "UPB", "FM"):
    groups = defaultdict(int)
    pairs = 0
    for row in rows["rows"]:
        raw, keep, _ = row["detailed_severity"][field]
        if row["stratum"] == "contains_C" and raw is not None and keep is not None:
            groups[row["group"]] += raw - keep
            pairs += 1
    total = sum(groups.values())
    remaining = [total - value for value in groups.values()]
    print(field, pairs, len(groups), total, min(remaining), max(remaining))
