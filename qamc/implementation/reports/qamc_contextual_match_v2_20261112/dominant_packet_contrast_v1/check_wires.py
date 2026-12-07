"""Reconstruct the actual 32 paired writer requests using the standalone operation."""
from collections import defaultdict
from pathlib import Path
from runpy import run_path
import json
import sys
from candidate import narrow_writer

here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
reports = research/"reports"/here.parent.name
root = research/"runs"/here.parent.name
uids = set()
for folder in (here.name, "dominant_packet_remainder_v1"):
    units = json.loads((root/folder/"private/Writer_MANIFEST.json").read_bytes())["units"]
    pairs = defaultdict(dict)
    for unit in units:
        u = unit["unit"]
        pairs[u["root_id"]][u["method"]] = unit["request"]
    ranks = run_path(str(reports/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](pairs)
    for u,wires in pairs.items():
        assert u not in uids
        uids.add(u)
        maps = [{r["memory_id"]:r[k] for r in ranks[u]["aggregation"]} for k in ("ipe_order","mle_order")]
        assert narrow_writer(wires["KEEP"], *maps) == wires["NARROW"]
assert len(uids) == 32
print("32/32 frozen modified requests reconstructed")
