"""Aggregate paired differences and worst/best outcomes on all assigned tasks."""
import json
import sys
from collections import Counter

result=json.load(sys.stdin)
prepared=json.load(open(sys.argv[1]))
wires={(h,a):w for h,a,w in prepared["jobs"]}
for uid,arm,h in prepared["links"]:
    if arm=="TRANSFER":
        instruction=wires[h,arm]["messages"][0]["content"].split("\n")[-1]
        result["rows"][uid]["procedure"]=instruction.split()[0]
rows=list(result["rows"].values())
panels={"all":rows,"earlier_exact_control":[r for r in rows if r["reused_control"]],
        "concurrent_control":[r for r in rows if not r["reused_control"]]}
panels.update({op:[r for r in rows if r["procedure"]==op] for op in sorted({r["procedure"] for r in rows})})
panels.update({s:[r for r in rows if r["stratum"]==s] for s in sorted({r["stratum"] for r in rows})})
tables={}
for name, subset in panels.items():
    tracks={}
    for j,track in enumerate(("detailed","figure14")):
        c=Counter()
        by_group=Counter()
        for r in subset:
            n=r["positions"]
            x,y,z=(r[a][j] for a in ("TRANSFER","CURRENT","archive"))
            c["assigned_positions"]+=n
            for arm,other in (("current",y),("archive",z)):
                c[arm+"_delta_min"]+=(x if x is not None else 0)-(other if other is not None else n)
                c[arm+"_delta_max"]+=(x if x is not None else n)-(other if other is not None else 0)
            if None in (x,y,z):
                c["missing_tasks"]+=1
                continue
            by_group[r["group"]]+=x-y
            c.update(tasks=1,positions=n,transfer=x,current=y,archive=z,wins=x>y,losses=x<y,ties=x==y)
        tracks[track]=dict(c)
        if by_group:
            tracks[track]["groups_won_tied_lost"]=[sum(v>0 for v in by_group.values()),
                sum(v==0 for v in by_group.values()),sum(v<0 for v in by_group.values())]
            tracks[track]["common_drop_one_group_gain"]=[sum(by_group.values())-max(by_group.values()),
                                                          sum(by_group.values())-min(by_group.values())]
    comparisons=Counter()
    for r in subset:
        arms=[r[arm] for arm in ("TRANSFER","CURRENT","archive")]
        if any(None in pair for pair in arms):
            continue
        x,y,z=arms
        comparisons["transfer_above_both_on_both_rubrics"]+=all(i>max(j,k) for i,j,k in zip(x,y,z))
        comparisons["transfer_below_both_on_both_rubrics"]+=all(i<min(j,k) for i,j,k in zip(x,y,z))
        if all(i==r["positions"] for i in z):
            comparisons["archive_perfect_on_both"]+=1
            comparisons["transfer_retained_perfect"]+=all(i==r["positions"] for i in x)
            comparisons["current_retained_perfect"]+=all(i==r["positions"] for i in y)
    group_net={}
    for r in subset:
        if None in r["TRANSFER"] or None in r["CURRENT"]:
            continue
        pair=group_net.setdefault(r["group"],[0,0])
        for j in range(2):
            pair[j]+=r["TRANSFER"][j]-r["CURRENT"][j]
    tables[name]=dict(groups_improved_both=sum(min(x)>0 for x in group_net.values()),joint=comparisons,groups=len({r["group"] for r in subset}),assigned=len(subset),tracks=tracks)
print(json.dumps(dict(tables=tables,screen=result["screen"],reused_writers=result["reused_writers"],states=result["states"],tokens=result["tokens"],dispatch=result["dispatch"]),indent=2))
