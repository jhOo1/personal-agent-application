"""Score both registered interventions on all assigned pairs, retaining missing bounds."""
from collections import Counter, defaultdict
import json
import sys
from random import Random
from fixed_writer_enrollment import materialize
from replay import ROOT, read
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows, joint_bounds

cards,pairs,jobs = materialize()
qwen = sys.argv[1:] == ["--qwen"]
if sys.argv[1:] and not qwen:
    raise ValueError("Unknown judge selection")
run_name = "qamc_p_fixed_writer_qwen_grading_v1" if qwen else "qamc_p_fixed_writer_history_v1_independent"
private = ROOT/run_name/"private"
results = read(private/"SETTLED.json")
assert jobs.keys()==results["writers"].keys()
rows = {r["uid"]:r for r in assigned_rows()}

def matches(grade, track):
    score = (grade.get("match") or {}) if track=="DetailedJudge" else grade
    return score.get("matched") if grade.get("status")=="OK" else None
tracks = ("DetailedJudge","Figure14Judge")

for uid,r in rows.items():
    c = cards[uid]
    if qwen and not r["cut"] and "COLD" in results["grades"][tracks[0]].get(uid,{}):
        r["protected"] = [matches(results["grades"][t][uid]["COLD"],t) for t in tracks]
    r["old"] = r["protected"] if c["sources"] and uses_specialist(c["task"]) else r["grounded"]
    for arm in ("KEEP","EMPTY"):
        if uid not in jobs:
            r[arm] = r["old"]
            continue
        r[arm]=[]
        for track in ("DetailedJudge","Figure14Judge"):
            grade = results["grades"][track].get(uid,{}).get(arm,{})
            r[arm].append(matches(grade,track))

def pair_stats(subset):
    bounds={arm:[0,0] for arm in ("KEEP","EMPTY","old")}
    group_delta=defaultdict(lambda:[0,0])
    counts=Counter()
    switches=Counter()
    for a,b in subset:
        values={arm:joint_bounds([rows[a],rows[b]],arm) for arm in bounds}
        for arm,(lo,hi) in values.items():
            bounds[arm][0]+=lo
            bounds[arm][1]+=hi
        x,y=values["KEEP"],values["EMPTY"]
        counts["unknown" if x[0]!=x[1] or y[0]!=y[1] else "win" if x[0]>y[0] else "loss" if x[0]<y[0] else "tie"]+=1
        if x[0]==x[1] and y[0]==y[1] and x[0]!=y[0]:
            losing = "EMPTY" if x[0] else "KEEP"
            sides=[]
            for side,uid in (("ignore",a),("applicable",b)):
                lo,hi=joint_bounds([rows[uid]],losing)
                if lo==hi==0:
                    sides.append(side)
                elif lo!=hi:
                    sides.append(side+"_unknown")
            switches[("gain/" if x[0] else "loss/")+"+".join(sides)]+=1
        g=group_delta[cards[a]["group"]]
        g[0]+=x[0]-y[1]
        g[1]+=x[1]-y[0]
    lower=sum(x for x,y in group_delta.values())
    upper=sum(y for x,y in group_delta.values())
    leave=[(lower-x,upper-y) for x,y in group_delta.values()]
    return dict(net_bounds=[lower,upper], leave_one_group_bounds=[min(lo for lo,hi in leave),max(hi for lo,hi in leave)],
                switch_sides=switches, pairs=len(subset),passes=bounds,comparisons=counts,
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
if qwen:
    from anchor_history_pairs import compare
    for r in rows.values():
        r["dispatch"]=r["old"]
        r["group"]=cards[r["uid"]]["group"]
    out["anchor_vs_query_only"]={s:compare([(rows[a],rows[b]) for a,b in pairs if rows[b]["stratum"]==s])
                                 for s in ("contains_C","B_only")}
    all_rows=list(rows.values())
    out["anchor_full"]=[]
    for i in range(2):
        eligible=[r for r in all_rows if r["old"][i] is not None]
        out["anchor_full"].append([len(eligible),sum(r["old"][i] for r in eligible),sum(r["positions"] for r in eligible)])
    arms=("old","rp","memadapter","empty","protected")
    common=[r for r in all_rows if all(None not in r[a] for a in arms)]
    out["league"]={s:{a:[sum(r[a][i] for r in common if s=="all" or r["stratum"]==s) for i in range(2)] for a in arms}
                   for s in ("all","all_A","B_only","contains_C")}
    out["league_n"]=[len(common),sum(r["positions"] for r in common)]
    # Anonymous group and task numbers agree with the archived portable rows.
    groups={}
    portable=[]
    for r in sorted(all_rows,key=lambda r:(r["family"],r["inputs"],r["stratum"])):
        portable.append(dict(group=groups.setdefault(r["group"],len(groups)),task=r["family"],task_history=r["inputs"],
                             stratum=r["stratum"],positions=r["positions"],intervened=r["uid"] in jobs,
                             scores={a:r[a] for a in (*arms,"KEEP","EMPTY")}))
    out["rows"]=portable
    out["cases"]={}
    for uid in jobs:
        short = "/".join(uid.split("/")[-2:])
        if short in {"explicit/147","implicit/094","multi/108"}:
            out["cases"][short]={a:rows[uid][a] for a in ("old","KEEP","EMPTY")}
    # Within-answer model sensitivity; all methods must have parsed outcomes.
    older=read(ROOT/"qamc_p_fixed_writer_history_v1_independent/private/SETTLED.json")
    sensitivity={}
    for i,t in enumerate(tracks):
        paired=[]
        grouped=defaultdict(list)
        for u in sorted(jobs):
            old_grades=older["grades"][t].get(u,{})
            gpt=[matches(old_grades.get(a,{}),t) for a in ("KEEP","EMPTY")]
            qwen_scores=[rows[u][a][i] for a in ("KEEP","EMPTY")]
            if None in gpt or None in qwen_scores:
                continue
            npos=rows[u]["positions"]
            paired.append([npos,*gpt,*qwen_scores])
            grouped[rows[u]["group"]].append([npos,gpt[0]-gpt[1],qwen_scores[0]-qwen_scores[1]])
        blocks=[list(map(sum,zip(*group))) for group in grouped.values()]
        rng=Random(20261204)
        samples=[[],[],[]]
        for _ in range(10000):
            npos,g,q=map(sum,zip(*rng.choices(blocks,k=len(blocks))))
            for dest,delta in zip(samples,(g,q,q-g)):
                dest.append(100*delta/npos)
        intervals=[]
        for v in samples:
            v.sort()
            intervals.append([round(v[249],2),round(v[9749],2)])
        sensitivity[t]=dict(common_source_groups=len(grouped),paired_interval_pp=dict(zip(("gpt","qwen","qwen_minus_gpt"),intervals)),common_tasks=len(paired),columns=["positions","GPT_KEEP","GPT_EMPTY","Qwen_KEEP","Qwen_EMPTY"],
                            totals=list(map(sum,zip(*paired))))
    out["same_answer_judge_sensitivity"]=sensitivity
    # Score variation on the very same texts is not a change in writer quality.
    out["fresh_keep_vs_archive"]={}
    for i,t in enumerate(tracks):
        stats={}
        for s in ("all_A","B_only","contains_C"):
            selected=[rows[u] for u in jobs if rows[u]["stratum"]==s and
                      all(rows[u][a][i] is not None for a in ("KEEP","EMPTY","old"))]
            diff=Counter()
            for r in selected:
                value=r["KEEP"][i]-r["old"][i]
                diff["win" if value>0 else "loss" if value<0 else "tie"]+=1
            stats[s]=dict(tasks=len(selected),positions=sum(r["positions"] for r in selected),
                          scores={a:sum(r[a][i] for r in selected) for a in ("KEEP","EMPTY","old")},
                          keep_vs_archive=dict(diff))
        out["fresh_keep_vs_archive"][t]=stats
print(json.dumps(out,indent=2))
