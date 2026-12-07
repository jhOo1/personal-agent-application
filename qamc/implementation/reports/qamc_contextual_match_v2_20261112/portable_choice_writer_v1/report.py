"""Aggregate paired differences and worst/best outcomes on all assigned tasks."""
import json
import sys
from collections import Counter

result=json.load(sys.stdin)
rows=list(result["rows"].values())
panels={"all":rows,"outside_discovery":[r for r in rows if not r["discovery"]],
        "discovery":[r for r in rows if r["discovery"]]}
panels.update({s:[r for r in rows if r["stratum"]==s] for s in sorted({r["stratum"] for r in rows})})
tables={}
for name, subset in panels.items():
    tracks={}
    for j,track in enumerate(("detailed","figure14")):
        c=Counter()
        by_group=Counter()
        for r in subset:
            n=r["positions"]
            x,y,z=(r[a][j] for a in ("CHOICE","CURRENT","archive"))
            c["assigned_positions"]+=n
            for arm,other in (("current",y),("archive",z)):
                c[arm+"_delta_min"]+=(x if x is not None else 0)-(other if other is not None else n)
                c[arm+"_delta_max"]+=(x if x is not None else n)-(other if other is not None else 0)
            if None in (x,y,z):
                c["missing_tasks"]+=1
                continue
            by_group[r["group"]]+=x-y
            c.update(tasks=1,positions=n,choice=x,current=y,archive=z,wins=x>y,losses=x<y,ties=x==y)
        tracks[track]=dict(c)
        if by_group:
            tracks[track]["groups_won_tied_lost"]=[sum(v>0 for v in by_group.values()),
                sum(v==0 for v in by_group.values()),sum(v<0 for v in by_group.values())]
            tracks[track]["common_drop_one_group_gain"]=[sum(by_group.values())-max(by_group.values()),
                                                          sum(by_group.values())-min(by_group.values())]
    comparisons=Counter()
    for r in subset:
        arms=[r[arm] for arm in ("CHOICE","CURRENT","archive")]
        if any(None in pair for pair in arms):
            continue
        x,y,z=arms
        comparisons["choice_above_both_on_both_rubrics"]+=all(i>max(j,k) for i,j,k in zip(x,y,z))
        comparisons["choice_below_both_on_both_rubrics"]+=all(i<min(j,k) for i,j,k in zip(x,y,z))
        if all(i==r["positions"] for i in z):
            comparisons["archive_perfect_on_both"]+=1
            comparisons["choice_retained_perfect"]+=all(i==r["positions"] for i in x)
            comparisons["current_retained_perfect"]+=all(i==r["positions"] for i in y)
    tables[name]=dict(joint=comparisons,groups=len({r["group"] for r in subset}),assigned=len(subset),tracks=tracks)
print(json.dumps(dict(tables=tables,states=result["states"],tokens=result["tokens"],dispatch=result["dispatch"]),indent=2))
