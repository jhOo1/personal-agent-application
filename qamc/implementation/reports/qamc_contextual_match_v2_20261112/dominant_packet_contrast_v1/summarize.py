"""Report paired changes and assigned-task bounds from private settlement counts."""
from collections import Counter
import json
from pathlib import Path
import sys

data = json.loads(Path(sys.argv[1]).read_text())
report = {k:v for k,v in data.items() if k != "rows"}
for i,track in enumerate(data["tracks"]):
    counts = Counter()
    for row in data["rows"]:
        n = row["positions"]
        a, b = row["keep"][i], row["narrow"][i]
        assert all(x is None or 0<=x<=n for x in (a,b))
        counts["delta_min"] += (b if b is not None else 0) - (a if a is not None else n)
        counts["delta_max"] += (b if b is not None else n) - (a if a is not None else 0)
        if None in (a,b):
            counts["missing_pairs"] += 1
            continue
        counts["paired"] += 1
        counts["positions"] += n
        counts["keep"] += a
        counts["narrow"] += b
        counts["keep_full"] += a==n
        counts["narrow_full"] += b==n
    report[track] = counts
signs=Counter()
for row in data["rows"]:
    if None not in row["keep"]+row["narrow"]:
        signs["/".join("+" if b>a else "-" if b<a else "=" for a,b in zip(row["keep"],row["narrow"]))] += 1
report["paired_directions"] = signs
print(json.dumps(report,indent=2))
