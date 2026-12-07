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
from importlib.util import spec_from_file_location,module_from_spec
def module(name,path):
    spec=spec_from_file_location(name,path)
    obj=module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj
renderer=module("emphasis",base/"expression_terminal_render_v1/render.py")
guard=module("span_guard",base/"compiled_letter_emphasis_v1/span_guard.py")
read,root=ctx["read"],ctx["root"]
dest=root/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
service=read_reference()[1]
rows=[]
for j in range(3):
    run=root/f"compiled_letter_temperature_one_v1/draw-{j}/private"
    assert read(run/"FROZEN.json")["service"]==service
    for r in read(run/"SETTLED.json")["rows"]:
        u=r["uid"]
        if u in ctx["changed"] or r["actor_status"]!="OK":
            continue
        c=ctx["cards"][u]
        assert c["partition"]=="development"
        wire=ctx["compiled"][u]
        assert sha(dict(wire,temperature=1.0))==r["actor_request_sha256"]
        visible=[s for s in c["sources"] if s["text"] in wire["messages"][0]["content"].splitlines()]
        use={s["memory_id"]:"use bold text" for s in visible if "bold text" in s["text"].lower()}
        old=r["answer"]
        new,span=renderer.render_expression(old,dict(task=c["task"],history=visible,uses=dict(expression=use)))
        if not span or guard.reject_truncated_title(new):
            continue
        i,k=span
        assert new==old[:i]+"**"+old[i:k]+"**"+old[k:]
        for arm,answer in (("plain",old),("emphasis",new)):
            rows.append(dict(uid=u,method=f"{arm}-{j}",actor_status="OK",answer=answer,score=None))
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
scores=ctx["scores"]
affected={(r["uid"],int(r["method"].split("-")[1])) for r in rows}
jobs={(r["uid"],r["method"]):ctx["panel"]["measures"](r["score"]) for r in data["rows"]}
def totals(scope):
    out={s:Counter() for s in ("plain","emphasis")}
    lower = upper = 0
    for u,j in scope:
        default=scores[u,j,"gate" if u in ctx["changed"] else "hybrid"]
        a,b=(jobs[u,f"{m}-{j}"] for m in out) if (u,j) in affected else (default,default)
        if (u,j) in affected:
            lower += (b["joint"] if b else 0) - (a["joint"] if a else 1)
            upper += (b["joint"] if b else 1) - (a["joint"] if a else 0)
        if a is not None and b is not None:
            for m,v in zip(out,(a,b)):
                out[m].update(v,valid=1)
    return dict(out, assigned_joint_delta_bounds=[lower,upper])
print(json.dumps(dict(changed_draws=len(affected),changed_letters=len({u for u,j in affected}),
     changed=totals(affected),outside=totals([(u,j) for u,j in affected if "Review medication history" not in ctx["cards"][u]["task"]["query"]]),
     common=totals(ctx["panel"]["matched"]),
     full=totals([(u,j) for u in ctx["roster"] for j in range(3)]),
     statuses=Counter(r["status"] for r in data["ledger"]),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"])),indent=2))
