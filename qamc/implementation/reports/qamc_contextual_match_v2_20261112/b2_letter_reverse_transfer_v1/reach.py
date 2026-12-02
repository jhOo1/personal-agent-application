"""Count prospective reach separately from the enrolled BenchPreS experiment."""
import json
from collections import Counter,defaultdict
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/"runs"/HERE.parent.name
test=run_path(str(HERE/"applicability.py"))["is_correspondence"]
base=ROOT/"b2_direct_packet_v1/private"
pin=json.loads((base/"FROZEN.json").read_text())
data=json.loads((base/"SETTLED.json").read_text())
counts=defaultdict(Counter)
assert len(pin["cards"])==len(data["traces"])==216
for uid,c in pin["cards"].items():
    pkt=data["traces"][uid]["GENERAL_ONE"]["writer_packet"]
    kind=c["domain"]
    counts[kind]["assigned"]+=1
    counts[kind]["query_trigger"]+=int(test(pkt["task"]["query"]))
assert sum(v["assigned"] for v in counts.values())==216
print(json.dumps(counts,sort_keys=True,indent=2))
