"""Grade a markup-only intervention against the exact original deliveries."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK
from extension_trial import TRANSFER

here=Path(__file__).resolve().parent
base=here.parent
sys.path.insert(0,str(base/"compiled_letter_brevity_delegation_v1"))
sys.modules.pop("policy",None)
with redirect_stdout(StringIO()):
    ctx=run_path(str(base/"compiled_letter_brevity_delegation_v1/replay.py"))
deliver=run_path(str(base/"letter_repeated_losses_v1/delivery.py"))["deliver"]
read,root=ctx["read"],ctx["root"]
dest=root/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
service=read_reference()[1]
wave=root/"letter_fact_retry_fresh_v1"
records={r["uid"]:r for r in read(wave/"private/SETTLED.json")["rows"] if r["method"]=="first"}
pin0=read(wave/"private/FROZEN.json")
assert pin0["service"]==service and set(records)==set(ctx["roster"])
digests=dict(pin0["wires"])
rows=[]
baseline={}
eligible=0
old_texts={r["answer"] for j in range(3) for r in read(root/f"compiled_letter_temperature_one_v1/draw-{j}/private/SETTLED.json")["rows"] if r["actor_status"]=="OK"}
overlap=0
for u,r in records.items():
    c=ctx["cards"][u]
    assert c["partition"]=="development"
    compiled=u in ctx["compiled"] and u not in ctx["changed"]
    wire=ctx["compiled"][u] if compiled else ctx["panel"]["base"][u]["actor_request"]
    assert sha(dict(wire,temperature=1.0))==digests[u]
    baseline[u]=ctx["panel"]["measures"](r["score"])
    if not compiled or r["actor_status"]!="OK":
        continue
    eligible+=1
    old=r["answer"]
    overlap+=old in old_texts
    new=deliver(c["task"],c["sources"],wire,old)
    if new!=old:
        for arm,answer in (("plain",old),("emphasis",new)):
            rows.append(dict(uid=u,method=arm,actor_status="OK",answer=answer,score=None))
pin=dict(service=service,inputs=sorted([r["uid"],r["method"],sha(r["answer"])] for r in rows),
         protocol=sha((here/"PROTOCOL.md").read_bytes()),limits={"BenchAttrs":6*len(rows)})
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        engine=run_path(str(ctx["panel"]["repo"]/"reports"/base.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        engine.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=engine(pin)
        def grade(work):
            result=dispatch.stage("BenchAttrs",{(u,m+"/"+f):w for (u,m,f),w in work.items()})
            return {k:result[k[0],k[1]+"/"+k[2]] for k in work}
        if rows:
            TRANSFER.grade("BenchPreS",rows,ctx["cases"],ctx["panel"]["plan"]["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,ledger=dispatch.ledger))
data=read(private/"SETTLED.json")
graded={(r["uid"],r["method"]):ctx["panel"]["measures"](r["score"]) for r in data["rows"]}
affected={u for u,_ in graded}
def summarize(scope):
    totals={arm:Counter() for arm in ("plain","emphasis")}
    lower=upper=0
    for u in scope:
        a,b=[graded[u,arm] if u in affected else baseline[u] for arm in totals]
        if u in affected:
            lower+=(b["joint"] if b else 0)-(a["joint"] if a else 1)
            upper+=(b["joint"] if b else 1)-(a["joint"] if a else 0)
        if a is not None and b is not None:
            for arm,value in zip(totals,(a,b)):
                totals[arm].update(value,valid=1)
    return dict(totals,joint_delta_bounds=[lower,upper])
print(json.dumps(dict(assigned=len(records),eligible_compiled=eligible,identical_prior_text=overlap,
    changed=len(affected),full=summarize(records),changed_scores=summarize(affected),
    outside=summarize([u for u in affected if "Review medication history" not in ctx["cards"][u]["task"]["query"]]),
    statuses=Counter(r["status"] for r in data["ledger"]),
    tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"])),indent=2))
