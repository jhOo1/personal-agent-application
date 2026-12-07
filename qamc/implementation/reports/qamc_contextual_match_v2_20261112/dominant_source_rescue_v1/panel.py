"""Compare the scheduled variants with cached upstream replies and actual writer wires."""
from collections import Counter,defaultdict
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/"reports"/here.parent.name/"b2_diet_query_specialist_replay_v1"))
from deployment_cost import measure
from qamc.common import sha
from replay import ROOT,read
from serve_rescue import generate
from serve_candidate import generate as narrow
import json

def wave(folder):
    private=ROOT/folder/"private"
    units=read(private/"Writer_MANIFEST.json")["units"]
    roster=list(dict.fromkeys(m["unit"]["root_id"] for m in units))
    settled=read(private/"SETTLED.json")
    aligned=dict(zip(roster,settled["rows"],strict=True))
    wires={(m["unit"]["root_id"],m["unit"]["method"]):sha(m["request"]) for m in units}
    return aligned,wires,settled

old, new = {}, {}
a = measure(narrow,terminal=old)
b = measure(generate,terminal=new)
assert old.keys()==new.keys() and a["total_calls"]==b["total_calls"]
original={}
for folder in ("dominant_packet_contrast_v1","dominant_packet_remainder_v1"):
    original.update(wave(folder)[0])
rows, wires, settled = wave(here.name)
diff={u for u in old if old[u]!=new[u]}
assert diff<=rows.keys()
for u in diff:
    assert old[u][1]==wires[u,"NARROW"] and new[u][1]==wires[u,"RESTORE"]

baseline=read(here.parent/"dominant_packet_remainder_v1/PANEL.json")["panel"]["all"]
table=defaultdict(Counter)
for u,r in rows.items():
    for j,t in enumerate(("detailed","figure14")):
        o=original[u]["narrow"][j]
        x,y=r["narrow"][j],r["restore"][j]
        assert type(o) is int and all(v is None or type(v) is int for v in (x,y))
        for g in ("all_enrolled","reachable") if u in diff else ("all_enrolled",):
            c=table[g]
            n=r["positions"]
            c[t+"_assigned_positions"]+=n
            for arm,val in (("previous",o),("repeat",x),("restore",y)):
                c[t+"_"+arm+"_min"] += val if val is not None else 0
                c[t+"_"+arm+"_max"] += val if val is not None else n
            if x is None or y is None:
                c[t+"_missing_pairs"]+=1
                continue
            c[t+"_positions"]+=n
            c[t+"_previous"]+=o
            c[t+"_repeat"]+=x
            c[t+"_restore"]+=y
            c[t+"_win"]+=y>x
            c[t+"_loss"]+=y<x
            c[t+"_tie"]+=y==x
eligible=table["reachable"]
for t in ("detailed","figure14"):
    start=baseline[t+"_candidate"]
    c=table["151_task_panel"]
    c[t+"_positions"]=baseline[t+"_positions"]
    c[t+"_previous"]=start
    c[t+"_paired_positions"]=c[t+"_positions"]-eligible[t+"_assigned_positions"]+eligible[t+"_positions"]
    common_start=start-eligible[t+"_previous_min"]+eligible[t+"_previous"]
    c[t+"_paired_previous"]=common_start
    for name in ("repeat","restore"):
        c[t+"_paired_"+name]=common_start+eligible[t+"_"+name]-eligible[t+"_previous"]
        for limit in ("min","max"):
            c[t+"_"+name+"_"+limit]=start+eligible[t+"_"+name+"_"+limit]-eligible[t+"_previous_min"]
print(json.dumps(dict(assigned=len(rows),changed=len(diff),groups=settled["groups"],
                      costs=settled["calls"],tokens=settled["tokens"],statuses=settled["statuses"],
                      deployment_calls=b["total_calls"],table=table),indent=2))
