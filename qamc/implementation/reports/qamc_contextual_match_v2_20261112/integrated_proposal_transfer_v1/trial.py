"""Matched fresh deployment of the registered operation on the integrated writer."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
from runpy import run_path
import sys

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
parent=here.parent
prior=parent/"integrated_letter_residuals_v1"
sys.path.insert(0,str(prior))
sys.modules.pop("policy",None)
with redirect_stdout(StringIO()):
    saved=run_path(str(prior/"replay.py"))
ctx=saved["ctx"]
prior_code=(parent/"letter_negotiable_proposal_v1/trial.py").read_text()
assignments={a.targets[0].id:a.value for a in ast.parse(prior_code).body
             if isinstance(a,ast.Assign) and isinstance(a.targets[0],ast.Name)}
cue=re.compile(ast.literal_eval(assignments["cue"].args[0]),re.I)
instruction=ast.literal_eval(assignments["instruction"]).strip()
jobs={}
routes={}
for uid in sorted(ctx["roster"]):
    card=ctx["cards"][uid]
    assert card["partition"]=="development" and not ctx["cases"][uid]["independent_confirmation"]
    if not cue.search(card["task"]["query"]):
        continue
    gate=uid in saved["gate_roster"]
    original=ctx["panel"]["base"][uid]["actor_request"] if gate else ctx["compiled"][uid]
    wire=dict(original,temperature=1.0)
    assert wire["model"]=="qwen3.8-flash" and wire["messages"][0]["role"] in ("system","user")
    messages=wire["messages"]
    jobs[uid,"plain"]=wire
    if messages[0]["role"]=="system":
        proposal=[dict(messages[0],content=instruction+"\n\n"+messages[0]["content"]),*messages[1:]]
    else:
        proposal=[dict(role="system",content=instruction),*messages]
    jobs[uid,"proposal"]=dict(wire,messages=proposal)
    routes[uid]="gate" if gate else "compiled"
assert len(ctx["roster"])==31 and routes
dest=ctx["root"]/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
probe=RANK["PROBE"]
service=read_reference()[1]
assert service==ctx["read"](ctx["root"]/"structured_letter_layout_v1/private/FROZEN.json")["service"]
pin=dict(service=service,limits=dict(Writer=len(jobs),BenchAttrs=6*len(jobs)),wires=sorted(sha(w) for w in jobs.values()),
         protocol=sha((here/"PROTOCOL.md").read_bytes()))
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        cls=run_path(str(repo/"reports"/parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        returned=engine.stage("Writer",jobs)
        rows=[dict(uid=u,method=m,actor_status=r["status"],answer=r.get("answer"),score=None) for (u,m),r in returned.items()]
        def grade(work):
            replies=engine.stage("BenchAttrs",{(u,k+"/"+f):w for (u,k,f),w in work.items()})
            return {key:replies[key[0],key[1]+"/"+key[2]] for key in work}
        TRANSFER.grade("BenchPreS",[r for r in rows if r["actor_status"]=="OK"],ctx["cases"],ctx["panel"]["plan"]["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,ledger=engine.ledger,dispatch=engine.stats))
data=ctx["read"](private/"SETTLED.json")
scores={(r["uid"],r["method"]):ctx["panel"]["measures"](r["score"]) for r in data["rows"]}
totals={m:Counter() for m in ("plain","proposal")}
transitions=Counter()
winning=set()
for u in routes:
    a,b=(scores[u,m] for m in totals)
    if a is None or b is None:
        transitions["missing"]+=1
        continue
    for m,v in zip(totals,(a,b)):
        totals[m].update(v)
    delta=b["joint"]-a["joint"]
    transitions["win" if delta>0 else "loss" if delta<0 else "tie"]+=1
    if delta>0:
        winning.add(ctx["cases"][u]["analysis_group_id"])
# Supplementary first-wave development replay. Reuse one common incumbent draw
# per untouched task, preserving unavailable grades and the same denominator.
roster_totals={m:v.copy() for m,v in totals.items()}
missing_unchanged=0
for u in sorted(set(ctx["roster"])-set(routes)):
    v=ctx["scores"][u,0,"gate" if u in ctx["changed"] else "hybrid"]
    if v is None:
        missing_unchanged+=1
    else:
        for t in roster_totals.values():
            t.update(v)
print(json.dumps(dict(roster=31,triggers=dict(Counter(routes.values())),paired_totals=totals,transitions=transitions,
    first_wave_totals=roster_totals,unchanged_missing=missing_unchanged,winning_profiles=len(winning),dispatch=data["dispatch"],calls=Counter(r["status"] for r in data["ledger"]),
    reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"]),
    unknown_usage=sum(not r.get("usage") for r in data["ledger"])),indent=2))
