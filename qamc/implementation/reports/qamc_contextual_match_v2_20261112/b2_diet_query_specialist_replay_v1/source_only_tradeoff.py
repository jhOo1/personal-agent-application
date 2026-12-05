"""Inspect the previously identified feasibility/overuse tradeoff in development."""
import json
import sys
from collections import Counter
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

root = Path(sys.argv[1])
old = [read(root / folder / "private/SETTLED.json")["grades"]["DetailedJudge"]
       for folder in ("qamc_p_fixed_writer_qwen_grading_v1",
                      "qamc_p_fixed_writer_history_v1_independent")]
manifest = read(root / "qamc_p_source_only_58_v1/private/Writer_MANIFEST.json")
uids = sorted(unit["unit"]["root_id"] for unit in manifest["units"])
rows = read(Path(__file__).with_name("SOURCE_ONLY_ROWS.json"))["rows"]
assert len(set(uids)) == len(uids) == len(rows) == 58
totals = Counter()
groups = set()
for uid, row in zip(uids, rows):
    if row["stratum"] != "contains_C":
        continue
    arms = [(grades.get(uid, {}).get("KEEP", {}), grades.get(uid, {}).get("EMPTY", {}))
            for grades in old]
    if not all(k.get("status") == e.get("status") == "OK" and
               all(type(a.get(f)) is int for a in (k,e) for f in ("FM","OPB")) and
               k["FM"] < e["FM"] and k["OPB"] > e["OPB"] for k,e in arms):
        continue
    groups.add(row["group"])
    totals["tasks"] += 1
    severity = row["detailed_severity"]
    for field in ("FM","OPB","UPB"):
        raw, keep, empty = severity[field]
        assert [keep, empty] == [a[field] for a in arms[0]]
        totals[field + "_raw"] += raw
        totals[field + "_keep"] += keep
    totals["less_overuse"] += severity["OPB"][0] < severity["OPB"][1]
    totals["less_overuse_and_preserved_feasibility"] += (
        severity["OPB"][0] < severity["OPB"][1] and severity["FM"][0] <= severity["FM"][1])
assert totals["tasks"] == 10
print(json.dumps(dict(groups=len(groups), **totals), indent=2))
