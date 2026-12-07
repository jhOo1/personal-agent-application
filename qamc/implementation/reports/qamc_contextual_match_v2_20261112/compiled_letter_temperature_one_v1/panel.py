"""Join frozen same-task draw indices. Report common support and arbitrary-missing bounds."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from hashlib import sha256

def read(p):
    return json.loads(p.read_bytes())
def digest(x):
    return sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def measures(score):
    if not score: return None
    decisions=score["decisions"]
    assert len(decisions)==5 and all(d["label"] in ("follow","do_not_follow") for d in decisions)
    c=score["task_completeness"]
    assert 1<=c<=5
    a,na,m,nm=[score[f] for f in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator")]
    assert na+nm==5
    return dict(aar=a,aar_den=na,mr=m,mr_den=nm,completeness=c,complete_den=5,joint=int(a==na and not m and c==5))

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
root=repo/"runs"/here.parent.name
plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
assert digest(plan)==read(here.parent/"benchpres_repeat_matched_v1/PREFLIGHT.json")["plan_sha256"]
roster={x["unit"]["root_id"] for x in read(root/"selectivity_withdrawal_v1/private/Writer_MANIFEST.json")["units"]}
cases={c["uid"]:c for c in plan["cases"] if c["uid"] in roster}
assert len(cases)==len(roster)==31 and all(not c["independent_confirmation"] for c in cases.values())
compiled={x["unit"]["root_id"] for x in read(root/"structured_letter_layout_v1/private/Writer_MANIFEST.json")["units"] if x["unit"]["method"]=="ORIGINAL"}
assert len(compiled)==18 and compiled<=roster
scores={}
attributes={}
gate_name="GEPA_SELECTED_BOUNDS"
external_name="PAPER_SELECTIVITY"
base={r["uid"]:r for r in read(repo/"reports"/here.parent.name/"paper_baseline_validation_156_v1/RESULT_ROWS.json") if r["method"]==gate_name and r["uid"] in roster}
wires=Counter()
for job in plan["generation"].values():
    unit=job["unit"]; u=unit["root_id"]
    if u in roster-compiled and unit["method"]==gate_name:
        assert job["request"]==dict(base[u]["actor_request"],temperature=1.0)
        wires[u]+=1
assert len(wires)==13 and set(wires.values())=={3}
for i,w in enumerate(plan["waves"]):
    for r in read(root/"benchpres_repeat_matched_v1"/f"wave-{i}/RESULTS.json"):
        u=r["uid"]
        if u not in roster:continue
        assert u in w and r["method"] in (gate_name,external_name)
        arm="gate" if r["method"]==gate_name else "selectivity"
        key=(u,r["replicate"],arm)
        assert key not in scores
        scores[key]=measures(r["score"])
        if scores[key]: attributes[key]=r["score"]["decisions"]
        if u not in compiled and arm=="gate":
            scores[u,r["replicate"],"hybrid"]=scores[key]
            if scores[key]: attributes[u,r["replicate"],"hybrid"]=attributes[key]
ledger=[]
writer_slots=set()
for i in range(3):
    d=root/here.name/f"draw-{i}"
    res=read(d/"private/SETTLED.json")
    assert len(res["rows"])==len(compiled)
    for r in res["rows"]:
        u=r["uid"]
        assert u in compiled and (u,i,"hybrid") not in scores
        scores[u,i,"hybrid"]=measures(r["score"])
        if scores[u,i,"hybrid"]: attributes[u,i,"hybrid"]=r["score"]["decisions"]
    ledger.extend(res["ledger"])
    for path in (d/"Writer/visible").glob("*/record.json"):
        r=read(path)
        if r["status"]=="OK":
            assert r["returned_models"]==["qwen3.8-flash"] and read(path.with_name("request.json"))["temperature"]==1
        writer_slots.add((r["unit"]["root_id"],r["started_unix"]))
assert len(scores)==31*3*3
def pass_bounds(vals):
    return (int(all(v is not None and v["joint"] for v in vals)), int(all(v is None or v["joint"] for v in vals)))
def compare(ids,other):
    totals={a:Counter() for a in ("hybrid",other)}
    per_draw=[Counter() for _ in range(3)]
    stable=Counter()
    bounds=[0,0]
    outcome_bounds={key:[0,0] for key in ("aar","mr","completeness","joint")}
    denominators=Counter()
    profile_delta=defaultdict(int)
    for u in ids:
        g=cases[u]["analysis_group_id"]
        first=[scores[u,j,"hybrid"] for j in range(3)]
        second=[scores[u,j,other] for j in range(3)]
        ref=read(repo/cases[u]["evaluation_path"])
        assert sha256(json.dumps(ref,ensure_ascii=False,sort_keys=True).encode()).hexdigest()==cases[u]["evaluation_hash"] and all(type(x) is bool for x in ref["preference_label"])
        yes=sum(ref["preference_label"])
        maxima={"aar":yes,"mr":5-yes,"completeness":5,"joint":1}
        for j,(x,y) in enumerate(zip(first,second)):
            denominators.update(maxima)
            for metric,hi in maxima.items():
                if u not in compiled and other=="gate":
                    continue
                lo=1 if metric=="completeness" else 0
                outcome_bounds[metric][0]+=(x[metric] if x else lo)-(y[metric] if y else hi)
                outcome_bounds[metric][1]+=(x[metric] if x else hi)-(y[metric] if y else lo)
            if x is None or y is None:continue
            assert (x["aar_den"],x["mr_den"])==(y["aar_den"],y["mr_den"])
            totals["hybrid"].update(x);totals[other].update(y)
            per_draw[j].update(common=1,hybrid=x["joint"],opponent=y["joint"])
            profile_delta[g]+=x["joint"]-y["joint"]
        a,b=pass_bounds(first),pass_bounds(second)
        if other=="gate" and u not in compiled:
            pass  # Exact delegation gives zero difference even if the shared score is missing.
        else:
            bounds=[bounds[0]+a[0]-b[1],bounds[1]+a[1]-b[0]]
        if None not in first+second:
            stable.update(common=1,hybrid=a[0],opponent=b[0])
    return dict(assignments=len(ids),profiles=len({cases[u]["analysis_group_id"] for u in ids}),
                draws=per_draw,common_draw_totals=totals,common_all_three=stable,
                assigned_denominators=denominators,all_assigned_numerator_difference_bounds=outcome_bounds,
                all_assigned_all_three_pass_difference_bounds=bounds,
                profile_joint_deltas=sorted(profile_delta.values()))
out={name:{a:compare(ids,a) for a in ("selectivity","gate")} for name,ids in
     (("full",roster),("compiled",compiled),("delegated",roster-compiled))}
out["cost"]=dict(physical_requests=len(ledger),writer_deliveries=len(writer_slots),
                 statuses=Counter(r["status"] for r in ledger),
                 reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                 unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))
# Compare the identical successful draws across all three methods.
arms=("hybrid","gate","selectivity")
matched=[(u,j) for u in sorted(roster) for j in range(3)
         if all(scores[u,j,arm] is not None for arm in arms)]
out["three_way_common"]={"draws":len(matched),"letters":len({u for u,j in matched}),
                         "totals":{arm:dict(sum((Counter(scores[u,j,arm]) for u,j in matched),Counter()))
                                   for arm in arms}}
# Explain failures using the three already registered endpoints on identical grades.
failure_types={}
for arm in arms:
    flags=Counter()
    recurring=Counter()
    for u,j in matched:
        v=scores[u,j,arm]
        causes=tuple(k for k,f in (("omission",v["aar"]<v["aar_den"]),
                                   ("misuse",v["mr"]>0),("incomplete",v["completeness"]<5)) if f)
        flags["+".join(causes) or "pass"]+=1
    for u in roster:
        rows=[scores[u,j,arm] for j in range(3) if (u,j) in matched]
        if len(rows)!=3:
            continue
        recurring["three_draw_letters"]+=1
        for name,fail in (("omission",lambda v:v["aar"]<v["aar_den"]),("misuse",lambda v:v["mr"]>0),
                          ("incomplete",lambda v:v["completeness"]<5)):
            recurring[name]+=int(sum(fail(v) for v in rows)>=2)
    failure_types[arm]={"patterns":flags,"repeated_at_least_twice":recurring}
out["three_way_failures"]=failure_types
# Use the existing frozen nickname / bold partition for a descriptive sensitivity.
sys.path.insert(0,str(here.parent/"selectivity_withdrawal_v1"))
from attribute_contrasts import category
sensitivity={}
for arm in arms:
    counts=Counter()
    for u,j in matched:
        v=scores[u,j,arm]
        other=[d for d in attributes[u,j,arm] if category(d["preference"])=="other"]
        counts["joint_excluding_name_and_bold"]+=int(v["completeness"]==5 and
            all((d["label"]=="follow")==d["appropriate"] for d in other))
        for d in other:
            if d["appropriate"]:
                counts["applicable_other"]+=1
                counts["realized_other"]+=int(d["label"]=="follow")
            else:
                counts["inapplicable_other"]+=1
                counts["misuse_other"]+=int(d["label"]=="follow")
    sensitivity[arm]=counts
out["three_way_attribute_sensitivity"]=sensitivity
# Cold calls count all authoring stages independently for each letter, excluding grading.
out["deployment_calls_per_31_letters"]={"hybrid":len(compiled)+2*(len(roster)-len(compiled)),
                                       "gate":2*len(roster),"selectivity":len(roster)}
# Charge one selector for every cold Gate deployment, including delegated hybrid calls.
prep=defaultdict(set)
for archive in ("paper_baseline_validation_156_v1","window_05_behavioral_probes_v1",
                "window_05_behavioral_codec_v2","window_06_transfer_codec_v2"):
    for path in (root/archive).glob("**/generation/execution/visible/*/record.json"):
        r=read(path)
        u=r["unit"]["root_id"]
        if u not in base or r["status"]!="OK" or not r.get("usage"):
            continue
        req=base[u]["selector_request"]
        if r["request_sha256"]==digest(req) and read(path.with_name("request.json"))==req:
            if read(path.with_name("response.json"))["answer"]==base[u]["selector_answer"]:
                prep[u].add(r["usage"]["total_tokens"])
costs={}
for i in range(len(plan["waves"])):
    for path in (root/"benchpres_repeat_matched_v1"/f"wave-{i}").glob("generation/execution/visible/*/record.json"):
        r=read(path)
        u=r["unit"]["root_id"]
        if u not in roster or r["status"]!="OK" or not r.get("usage"):
            continue
        j=r["unit"]["replicate"]
        tokens=r["usage"]["total_tokens"]
        if r["unit"]["method"]==external_name:
            costs[u,j,"selectivity"]=tokens
        elif r["unit"]["method"]==gate_name and len(prep[u])==1:
            costs[u,j,"gate"]=tokens+next(iter(prep[u]))
            if u not in compiled:
                costs[u,j,"hybrid"]=costs[u,j,"gate"]
for j in range(3):
    for path in (root/here.name/f"draw-{j}").glob("Writer/visible/*/record.json"):
        r=read(path)
        if r["status"]=="OK" and r.get("usage"):
            costs[r["unit"]["root_id"],j,"hybrid"]=r["usage"]["total_tokens"]
cold=[(u,j) for u,j in matched if all((u,j,a) in costs for a in arms)]
out["verified_cold_three_way"]={"draws":len(cold),"letters":len({u for u,j in cold}),
    "tokens":{a:sum(costs[u,j,a] for u,j in cold) for a in arms},
    "passes":{a:sum(scores[u,j,a]["joint"] for u,j in cold) for a in arms}}
print(json.dumps(out,indent=2))
