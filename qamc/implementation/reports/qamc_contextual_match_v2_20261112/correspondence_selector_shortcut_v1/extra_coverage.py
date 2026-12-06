"""Apply the unchanged compiler on additional exposed tasks; never load protected bodies."""
from collections import Counter
from pathlib import Path
import json
import sys

from correspondence_compiler import compile_wire
from serve_correspondence import correspondence

BASE=Path(__file__).resolve().parent.parent.name
def read(p):
    return json.loads(p.read_bytes())


def inputs(repo):
    root=repo/"runs"/BASE
    plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    typical=set(read(root/"b2_typical_unrun_v1/private/panel.json")["uids"])
    def groups(partition):
        return {c["analysis_group_id"] for c in plan["cases"] if cards.get(c["uid"],{}).get("partition")==partition}
    known,hold=groups("development"),groups("phase_check")
    assert known.isdisjoint(hold)
    extra={c["uid"]:c for c in plan["cases"] if c["uid"] not in cards and c["uid"] not in typical
           and c["analysis_group_id"] in known and not c["independent_confirmation"]}
    assert len(extra)==7
    wires={(x["unit"]["root_id"],x["unit"]["method"]):x["request"] for x in plan["generation"].values()
           if x["unit"]["replicate"]==0 and x["unit"]["root_id"] in extra}
    compiled={}
    for u,c in extra.items():
        public=read(repo/c["public_path"])
        assert public["uid"]==u
        texts=[m["text"] for m in public["memories"]]
        original=wires[u,"PAPER_SELECTIVITY"]
        wire=compile_wire(public["query"],texts,original,correspondence=correspondence)
        has_gate=(u,"GEPA_SELECTED_BOUNDS") in wires
        compiled[u]=(wire,has_gate)
    return plan,extra,compiled


def analyze(repo):
    _,extra,compiled=inputs(repo)
    counts=Counter()
    for wire,has_gate in compiled.values():
        counts[("stored_gate" if has_gate else "missing_gate")+"/"+("compiled" if wire is not None else "delegated")]+=1
    return dict(extra_exposed_tasks=len(extra),groups=len({c["analysis_group_id"] for c in extra.values()}),
                profile_status="already in development",routes=counts)

if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2))
