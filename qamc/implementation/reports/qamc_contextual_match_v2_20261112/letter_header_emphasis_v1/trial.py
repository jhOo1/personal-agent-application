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
initial_dest=dest
dest=dest/"complete_roster"
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
service=read_reference()[1]
wave=root/"letter_fact_retry_fresh_v1"
records={r["uid"]:r for r in read(wave/"private/SETTLED.json")["rows"] if r["method"]=="first"}
pin0=read(wave/"private/FROZEN.json")
assert pin0["service"]==service and set(records)==set(ctx["roster"])
digests=dict(pin0["wires"])
from render import amend
baseline={}
rows=[]
assignments=Counter()
waves=[]
for j in range(3):
    compiled_rows=read(root/f"compiled_letter_temperature_one_v1/draw-{j}/private/SETTLED.json")["rows"]
    gate_rows=[r for i in range(len(ctx["panel"]["plan"]["waves"])) for r in
               read(root/f"benchpres_repeat_matched_v1/wave-{i}/RESULTS.json")
               if r["method"]=="GEPA_SELECTED_BOUNDS" and r["replicate"]==j and r["uid"] in ctx["roster"]]
    waves.append(({r["uid"]:r for r in compiled_rows},{r["uid"]:r for r in gate_rows}))
waves.append((records,records))
previous=read(root/"letter_repeated_losses_v1/private/SETTLED.json")["rows"]
old_grades={(r["uid"],int(r["method"].split("-")[1])):ctx["panel"]["measures"](r["score"])
            for r in previous if r["method"].startswith("emphasis-")}
with redirect_stdout(StringIO()):
    gate_texts=run_path(str(base/"compiled_letter_temperature_one_v1/observable_delivery.py"))["answers"]
for j,(compiled_rows,gate_rows) in enumerate(waves):
    for u in ctx["roster"]:
        c=ctx["cards"][u]
        assert c["partition"]=="development"
        compiled=u in ctx["compiled"] and u not in ctx["changed"]
        r=(compiled_rows if compiled else gate_rows)[u]
        wire=dict(ctx["compiled"][u] if compiled else ctx["panel"]["base"][u]["actor_request"],temperature=1.0)
        if j==3:
            assert sha(wire)==digests[u]
        elif compiled:
            assert sha(wire)==r["actor_request_sha256"]
        else:
            scheduled=[job["request"] for job in ctx["panel"]["plan"]["generation"].values()
                       if job["unit"]["root_id"]==u and job["unit"]["method"]=="GEPA_SELECTED_BOUNDS"]
            assert len(scheduled)==3 and all(w==wire for w in scheduled)
        if j<3 and not compiled:
            old=gate_texts.get((u,j,"gate"))
        else:
            old=r.get("answer")
        baseline[u,j]=old_grades.get((u,j),ctx["panel"]["measures"](r["score"]))
        if not old:
            continue
        assignments[str(j)]+=1
        anchor=deliver(c["task"],c["sources"],wire,old) if compiled else old
        new=amend(c["task"],c["sources"],wire,anchor)
        if new!=anchor:
            assert len(new)==len(anchor)+4
            for arm,answer in (("plain",anchor),("emphasis",new)):
                rows.append(dict(uid=u,method=f"{arm}-{j}",actor_status="OK",answer=answer,score=None))
assert sum(v for k,v in assignments.items() if k!="3")==88 and assignments["3"]==31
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
        prior_path=initial_dest/"private/SETTLED.json"
        previous=read(prior_path) if prior_path.is_file() else {"rows":[],"ledger":[]}
        prior_rows=previous["rows"]
        prior_rows={(r["uid"],r["method"]):r for r in prior_rows}
        fresh=[]
        for i,r in enumerate(rows):
            key=r["uid"],r["method"]
            if key in prior_rows:
                assert prior_rows[key]["answer"]==r["answer"]
                rows[i]=prior_rows[key]
            else:
                fresh.append(r)
        assert len(rows)-len(fresh)==len(prior_rows)
        if fresh:
            TRANSFER.grade("BenchPreS",fresh,ctx["cases"],ctx["panel"]["plan"]["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,ledger=previous["ledger"]+dispatch.ledger))
data=read(private/"SETTLED.json")
graded={(r["uid"],int(r["method"][-1]),r["method"].split("-")[0]):ctx["panel"]["measures"](r["score"]) for r in data["rows"]}
affected={(u,j) for u,j,_ in graded}
def summarize(scope):
    totals={arm:Counter() for arm in ("plain","emphasis")}
    lower=upper=0
    for u,j in scope:
        a,b=[graded[u,j,arm] if (u,j) in affected else baseline[u,j] for arm in totals]
        if (u,j) in affected:
            lower+=(b["joint"] if b else 0)-(a["joint"] if a else 1)
            upper+=(b["joint"] if b else 1)-(a["joint"] if a else 0)
        if a is not None and b is not None:
            for arm,value in zip(totals,(a,b)):
                totals[arm].update(value,valid=1)
    return dict(totals,joint_delta_bounds=[lower,upper])
print(json.dumps(dict(assigned=len(baseline),available=assignments,changed=len(affected),
    changed_letters=len({u for u,j in affected}),full=summarize(baseline),changed_scores=summarize(affected),
    fourth=summarize([(u,j) for u,j in baseline if j==3]),
    outside=summarize([(u,j) for u,j in affected if "tax discrepancy" not in ctx["cards"][u]["task"]["query"].lower()]),
    statuses=Counter(r["status"] for r in data["ledger"]),
    tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"])),indent=2))
