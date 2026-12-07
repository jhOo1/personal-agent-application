from pathlib import Path
import json
import sys

here=Path(__file__).resolve().parent
research=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(research/"reports"/here.parent.name/"b2_diet_query_specialist_replay_v1"))
from deployment_cost import measure
from replay import ROOT,read
from qamc.common import sha
from support_writer import generate,prior
from serve_scheduled import generate as anchor

wires={}
def schedule(fn):
    terminal={}
    def route(task,sources,request):
        def call(stage,wire):
            if stage in ("Actor","Writer"):
                wires[sha(wire)]=wire
            return request(stage,wire)
        return fn(task,sources,call)
    cost=measure(route,terminal=terminal)
    return terminal,cost["total_calls"]
old,old_cost=schedule(prior)
new,new_cost=schedule(generate)
assert old.keys()==new.keys() and len(new)==216
cards=read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
jobs={}
for u in sorted(old):
    if new[u]!=old[u]:
        assert cards[u]["domain"]=="RPEval"
        jobs[u]=dict(PRIOR=wires[old[u][1]],OPTIONAL=wires[new[u][1]])
anchor_terminal,_=schedule(anchor)
assert all(anchor_terminal[u]==old[u] for u in jobs)
private=ROOT/here.name/"private"
private.mkdir(mode=0o700,exist_ok=True,parents=True)
path=private/"jobs.json"
data=dict(jobs=jobs,old_cost=old_cost,new_cost=new_cost)
if path.exists():
    assert read(path)==data
else:
    path.write_text(json.dumps(data,ensure_ascii=False))
print(json.dumps(dict(changed=len(jobs),old=old_cost,new=new_cost)))
