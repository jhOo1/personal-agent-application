"""Keep the intact packet when narrowing would discard any reader's top-C source."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from removal_outcomes import collect, read

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1]).resolve()
root = repo/"runs"/here.parent.name
original_rows = run_path(str(repo/"reports"/here.parent.name/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"]
report = defaultdict(Counter)
for wave in ("dominant_packet_contrast_v1",here.name):
    jobs = read(root/wave/"private/Writer_MANIFEST.json")["units"]
    visible = defaultdict(dict)
    for entry in jobs:
        unit = entry["unit"]
        packet = json.loads(entry["request"]["messages"][1]["content"])
        visible[unit["root_id"]][unit["method"]] = {m["memory_id"] for m in packet["history"]}
    ranks = original_rows(visible)
    for uid, labels, row in collect(root,wave):
        withdrawn = visible[uid]["KEEP"] - visible[uid]["NARROW"]
        fallback = any(x["memory_id"] in withdrawn and
                       "C" in (x["ipe_order"][0],x["mle_order"][0]) for x in ranks[uid]["aggregation"])
        group = report[wave]
        group["tasks"] += 1
        group["fallbacks"] += fallback
        if fallback:
            group.update({"restored_"+k:v for k,v in labels.items()})
        for i,t in enumerate(("detailed","figure14")):
            full, narrow = row["keep"][i],row["narrow"][i]
            assert type(full) is int and type(narrow) is int
            group[t+"_narrow"] += narrow
            group[t+"_guarded"] += full if fallback else narrow
            group[t+"_positions"] += row["positions"]
print(json.dumps(report,indent=2))
