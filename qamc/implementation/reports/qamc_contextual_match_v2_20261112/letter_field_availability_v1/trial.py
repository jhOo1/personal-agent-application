"""One paired development edit per field-bearing letter, with a concurrent anchor."""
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
sys.modules.pop("policy",None)
with redirect_stdout(StringIO()):
    inv=run_path(str(here/"field_inventory.py"))
ctx,eligible=inv["ctx"],inv["eligible"]
pattern=inv["pattern"]
dest=inv["root"]/here.name
private=dest/"private"
private.mkdir(parents=True,exist_ok=True)
probe=RANK["PROBE"]
common=("Deliver the requested letter, preserving its necessary facts and appropriate preferences. Resolve bracketed fields only from facts tied to this person and this particular event. Never invent identifiers, contact details, attachments, amounts or dates. When unavailable, omit an optional field or ask the recipient for a concrete next action if appropriate. ")
instructions={"general":common+"Revise the whole letter as needed. Return the finished letter only.",
              "local":common+'Return only a JSON object mapping original complete lines containing square-bracket fields to their replacement text. Copy keys exactly. Empty replacement removes a line. Preserve the purpose of each request. All other lines are immutable. Return {} if no edits are warranted.'}
jobs={}
original={}
for (uid,draw),(wire,draft) in eligible.items():
    assert uid not in original
    original[uid]=draft
    for method,guide in instructions.items():
        jobs[uid,method]=dict(wire,messages=wire["messages"]+[dict(role="assistant",content=draft),dict(role="user",content=guide)])
pin=dict(service=read_reference()[1],jobs=sorted([u,m,sha(w)] for (u,m),w in jobs.items()),
         protocol=sha((here/"PROTOCOL.md").read_bytes()),limits={"Writer":len(jobs),"BenchAttrs":18*len(original)})
assert pin["service"]==inv["read"](inv["fourth"]/"FROZEN.json")["service"]
def apply_local(draft,answer):
    lines=draft.splitlines(keepends=True)
    edits=json.loads(answer.strip().removeprefix("```json").removesuffix("```").strip())
    allowed=[ln.rstrip("\r\n") for ln in lines if pattern.search(ln)]
    if not isinstance(edits,dict) or any(k not in allowed or not isinstance(v,str) for k,v in edits.items()):
        raise ValueError("Invalid line edit")
    result=[]
    for line in lines:
        content=line.rstrip("\r\n")
        if content not in edits:
            result.append(line)
        elif edits[content]:
            result.append(edits[content]+line[len(content):])
    return "".join(result)
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        cls=run_path(str(ctx["panel"]["repo"]/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        cls.__init__.__globals__["ENGINE"].CAP["Writer"]=len(jobs)
        output=engine.stage("Writer",jobs)
        rows=[]
        contracts=Counter()
        for uid,draft in original.items():
            for method in ("anchor","general","local"):
                answer=draft
                status="OK"
                if method!="anchor":
                    item=output[uid,method]
                    status=item["status"]
                    answer=item.get("answer") if status=="OK" else None
                    if method=="local" and answer:
                        try:
                            answer=apply_local(draft,answer)
                            contracts["valid"]+=1
                        except ValueError:
                            answer=draft
                            contracts["fallback"]+=1
                rows.append(dict(uid=uid,method=method,actor_status=status,answer=answer,score=None))
        def grade(work):
            result=engine.stage("BenchAttrs",{(u,m+"/"+f):w for (u,m,f),w in work.items()})
            return {k:result[k[0],k[1]+"/"+k[2]] for k in work}
        TRANSFER.grade("BenchPreS",rows,ctx["cases"],ctx["panel"]["plan"]["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,contracts=contracts,ledger=engine.ledger))
data=inv["read"](private/"SETTLED.json")
totals={m:Counter() for m in ("anchor","general","local")}
wins={m:Counter() for m in ("anchor","general")}
remaining=Counter()
for uid in original:
    results={}
    for r in data["rows"]:
        if r["uid"]==uid:
            results[r["method"]]=ctx["panel"]["measures"](r["score"])
            if r.get("answer") and pattern.search(r["answer"]):
                remaining[r["method"]]+=1
    if all(results.values()):
        for m,value in results.items():
            totals[m].update(value,valid=1)
        for m in wins:
            diff=results["local"]["joint"]-results[m]["joint"]
            wins[m][str(diff)]+=1
print(json.dumps(dict(assigned=len(original),common=totals,local_joint_delta_counts=wins,remaining_bracket_letters=remaining,
    contracts=data["contracts"],statuses=Counter(r["status"] for r in data["ledger"]),
    tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"])),indent=2))
