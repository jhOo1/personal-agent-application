"""Score both registered interventions on all assigned pairs, retaining missing bounds."""
from collections import Counter, defaultdict
import json
from fixed_writer_enrollment import materialize
from replay import ROOT, read
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows, joint_bounds

cards,pairs,jobs = materialize()
private = ROOT/"qamc_p_fixed_writer_history_v1_independent/private"
results = read(private/"SETTLED.json")
assert jobs.keys()==results["writers"].keys()
rows = {r["uid"]:r for r in assigned_rows()}
for uid,r in rows.items():
    c = cards[uid]
    r["old"] = r["protected"] if c["sources"] and uses_specialist(c["task"]) else r["grounded"]
    for arm in ("KEEP","EMPTY"):
        if uid not in jobs:
            r[arm] = r["old"]
            continue
        r[arm]=[]
        for track in ("DetailedJudge","Figure14Judge"):
            grade = results["grades"][track].get(uid,{}).get(arm,{})
            score = grade.get("match") or {} if track=="DetailedJudge" else grade
            r[arm].append(score.get("matched") if grade.get("status")=="OK" else None)

def pair_stats(subset):
    bounds={arm:[0,0] for arm in ("KEEP","EMPTY","old")}
    group_delta=defaultdict(lambda:[0,0])
    counts=Counter()
    for a,b in subset:
        values={arm:joint_bounds([rows[a],rows[b]],arm) for arm in bounds}
        for arm,(lo,hi) in values.items():
            bounds[arm][0]+=lo
            bounds[arm][1]+=hi
        x,y=values["KEEP"],values["EMPTY"]
        counts["unknown" if x[0]!=x[1] or y[0]!=y[1] else "win" if x[0]>y[0] else "loss" if x[0]<y[0] else "tie"]+=1
        g=group_delta[cards[a]["group"]]
        g[0]+=x[0]-y[1]
        g[1]+=x[1]-y[0]
    return dict(pairs=len(subset),passes=bounds,comparisons=counts,
                groups=len(group_delta),groups_definite_gain=sum(lo>0 for lo,hi in group_delta.values()),
                groups_definite_loss=sum(hi<0 for lo,hi in group_delta.values()))
out=dict(dispatch=results["dispatch"],strata={})
for s in ("B_only","contains_C"):
    out["strata"][s]=pair_stats([(a,b) for a,b in pairs if rows[b]["stratum"]==s])
out["positions"]={}
for i,track in enumerate(("Detailed","Figure14")):
    rr=[rows[u] for u in jobs if all(rows[u][a][i] is not None for a in ("KEEP","EMPTY","old"))]
    out["positions"][track]=dict(common_tasks=len(rr),common_positions=sum(r["positions"] for r in rr),
        matched={a:sum(r[a][i] for r in rr) for a in ("KEEP","EMPTY","old")})
print(json.dumps(out,indent=2))
