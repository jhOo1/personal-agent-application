"""Aggregate the frozen new wave including matched and all-assigned contrasts."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
private = Path(sys.argv[1])/"runs"/here.parent.name/here.name/"private"
def read(name):
    return json.loads((private/name).read_bytes())
result, choices = read("SETTLED.json"), read("CHOICES.json")
by_key = {(r["uid"],r["method"]):r for r in result["rows"]}
def metric(row):
    s = row["score"]
    if not s:
        return None
    a,d,m,n,c = (s[k] for k in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"))
    return dict(joint=int(a==d and m==0 and c==5),aar=a,aar_den=d,mr=m,mr_den=n,completeness=c,letters=1)
counts, totals = Counter(), defaultdict(Counter)
bounds = [0,0]
paired_changes = Counter()
for uid, flags in choices.items():
    first = by_key[uid,"first"]
    second = by_key.get((uid,"second"))
    f = metric(first)
    alt_available = second is not None and second["actor_status"]=="OK"
    other = metric(second) if alt_available else f
    style = other if flags["style"] else f
    chosen = other if flags["guarded"] else f
    counts.update(assignments=1,retries=second is not None,style_replaced=flags["style"],
                  guard_replaced=flags["guarded"],failed_first=first["actor_status"]!="OK")
    if flags["guarded"]:
        bounds[0]+=(chosen["joint"] if chosen else 0)-(f["joint"] if f else 1)
        bounds[1]+=(chosen["joint"] if chosen else 1)-(f["joint"] if f else 0)
    if any(s is None for s in (f,other,style,chosen)):
        continue
    if flags["style"]:
        paired_changes[str((style["joint"]-f["joint"],style["aar"]-f["aar"],
                            style["mr"]-f["mr"],style["completeness"]-f["completeness"]))]+=1
    for key,s in (("first",f),("style",style),("guard",chosen)):
        totals[key].update(s)
    totals["uniform_x2"].update(f)
    totals["uniform_x2"].update(other)
costs = defaultdict(Counter)
for stage in result["stats"]:
    for path in (private.parent/stage/"visible").glob("*/record.json"):
        rec=json.loads(path.read_bytes())
        cost=costs[stage]
        if rec["status"]=="OK":
            assert rec["returned_models"] == ["qwen3.8-flash"]
        cost["requests"]+=1
        cost[rec["status"]]+=1
        if rec.get("usage") and "total_tokens" in rec["usage"]:
            cost["reported_tokens"]+=rec["usage"]["total_tokens"]
        else:
            cost["unknown_usage"]+=1
    assert costs[stage]["requests"]==result["stats"][stage]["new_dispatch_slots"]
print(json.dumps(dict(style_changed_pair_deltas=paired_changes,costs=costs,counts=counts,totals=totals,all_assigned_joint_delta=bounds,
                      dispatch=result["stats"]),indent=2))
