"""Aggregate paired Match, full matches, leave-one-group-out and missing-score bounds."""
import json
import sys
from pathlib import Path
data=json.loads(Path(sys.argv[1]).read_bytes())
arms=("archived","control","substitute")
summary={"assigned":len(data["rows"]),"eligible":data["eligible"],"statuses":data["statuses"],"tokens":data["tokens"]}
for section in ("all",*sorted({r["stratum"] for r in data["rows"]})):
    assigned=[r for r in data["rows"] if section=="all" or r["stratum"]==section]
    common=[r for r in assigned if all(None not in r[a] for a in arms)]
    result=dict(assigned=len(assigned),common=len(common),positions=sum(r["positions"] for r in common))
    for a in arms:
        result[a]=dict(match=[sum(r[a][t] for r in common) for t in (0,1)],
                       whole=[sum(r[a][t]==r["positions"] for r in common) for t in (0,1)])
    for a in arms[:2]:
        effects=[]
        for t in (0,1):
            deltas=[r["substitute"][t]-r[a][t] for r in common]
            lo=hi=0
            for r in assigned:
                x,y,n=r["substitute"][t],r[a][t],r["positions"]
                lo+=(x if x is not None else 0)-(y if y is not None else n)
                hi+=(x if x is not None else n)-(y if y is not None else 0)
            effects.append(dict(wins=sum(d>0 for d in deltas),losses=sum(d<0 for d in deltas),
                                worst_leave_one=sum(deltas)-max(deltas) if deltas else None,
                                all_assigned_delta_bounds=[lo,hi]))
        result["vs_"+a]=effects
    summary[section]=result
print(json.dumps(summary,indent=2))
