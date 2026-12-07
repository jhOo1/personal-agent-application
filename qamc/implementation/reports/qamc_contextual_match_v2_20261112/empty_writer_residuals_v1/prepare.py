"""Replay the deployed endpoint, sharing the same draw for identical visible requests."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys

from practice import adapt
from qamc.common import sha

here = Path(__file__).resolve().parent
research = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(here.parent/"source_exclusion_rescue_v1"))
sys.path.insert(0,str(research/"reports"/here.parent.name/"b2_diet_query_specialist_replay_v1"))
from deployment_cost import measure
from exclusion_policy import generate
from replay import ROOT as root, read

wires = {}
def capture(task, sources, request):
    def observe(stage, wire):
        if stage in ("Actor","Writer"):
            wires[sha(wire)] = wire
        return request(stage,wire)
    return generate(task,sources,observe)

terminal = {}
with redirect_stdout(StringIO()):
    measure(capture,terminal=terminal)
cards = read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
assert cards.keys() == terminal.keys() and len(cards) == 216
run = root/here.name
private = run/"private"
jobs, links, queries = {}, {}, {}
for u, card in cards.items():
    wire = wires[terminal[u][1]]
    query = card["task"]["query"]
    other = adapt(query,wire)
    if other == wire:
        continue
    assert card["domain"]=="RPEval"
    queries[u] = query
    for arm, w in (("PRIOR",wire),("PRACTICE",other)):
        links[u,arm] = sha(w)
        jobs[sha(w),arm] = w
private.mkdir(parents=True,exist_ok=True)
path = private/"practice_jobs.json"
data = dict(jobs=[[h,m,w] for (h,m),w in jobs.items()],links=[[u,m,h] for (u,m),h in links.items()],queries=queries,
            positions={u:cards[u]["positions"] for u in queries})
if path.exists():
    assert json.loads(path.read_bytes()) == data
else:
    path.write_text(json.dumps(data,ensure_ascii=False))
