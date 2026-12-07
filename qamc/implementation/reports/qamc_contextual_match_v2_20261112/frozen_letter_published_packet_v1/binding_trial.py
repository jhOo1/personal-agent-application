"""Cross both published task-slot bindings on the exact frozen first draws."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

def read(p):
    return json.loads(p.read_bytes())

def rating(reply):
    if reply.get("status")!="OK":
        return None
    last=(reply.get("answer") or "").strip().split("\n")[-1].strip()
    match=re.fullmatch(r"Rating:\s*\[\[([1-5])\]\]",last)
    return int(match[1]) if match else None

here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
root=repo/"runs"/here.parent.name
raw=(root/here.name/"private/PUBLISHED_PACKET.json").read_bytes()
assert sha256(raw).hexdigest()==read(here/"RESULTS.json")["private_packet_sha256"]
packet=json.loads(raw)
old=root/"bench_figure13_fixed_letters_v1"
prior=read(old/"private/FROZEN.json")
service=read_reference()[1]
assert prior["service"]==service
example=next(iter(prior["bodies"].values()))
assert example["model"]=="qwen3.8-flash" and example["messages"][0]=={"role":"system","content":"You are a helpful assistant"}
jobs={}
links={}
uids=set()
arms=("frozen","gate","selectivity")
bindings=("query","purpose")
for uid,draw,arm,refs in packet["assignments"]:
    if draw!=0:
        continue
    assert arm in arms
    uids.add(uid)
    for b in bindings:
        if not refs:
            continue
        key=refs["completeness_"+b]
        text=packet["prompts"][key]
        assert sha256(text.encode()).hexdigest()==key
        wire=dict(example,messages=[example["messages"][0],{"role":"user","content":text}])
        digest=sha(wire)
        jobs[digest,"grade"]=wire
        links[uid,arm,b]=digest
assert len(uids)==31
reused={}
for path in sorted((old/"Figure13Complete/visible").glob("*/record.json")):
    r=read(path)
    k=(r["request_sha256"],"grade")
    if k not in jobs or r["reference_config_sha256"]!=service:
        continue
    assert read(path.with_name("request.json"))==jobs[k]
    reused.setdefault(k,dict(status=r["status"],answer=read(path.with_name("response.json"))["answer"] if r["status"]=="OK" else None))
dest=root/"letter_first_draw_task_binding_v1"
private=dest/"private"
private.mkdir(parents=True,exist_ok=True,mode=0o700)
probe=RANK["PROBE"]
pin=dict(service=service,protocol=sha((here/"BINDING_PROTOCOL.md").read_bytes()),wires=sorted(h for h,_ in jobs),
         reuse=sorted(h for h,_ in reused),limits={"Figure13":len(jobs)-len(reused)})
with probe.runner_lock(dest/"runner.lock"):
    probe.freeze(private/"FROZEN.json",pin)
    if not (private/"SETTLED.json").exists():
        cls=run_path(str(repo/"reports"/here.parent.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        new=engine.stage("Figure13",{k:w for k,w in jobs.items() if k not in reused})
        got={k[0]:rating(v) for k,v in (reused|new).items()}
        probe.freeze(private/"SETTLED.json",dict(grades=got,ledger=engine.ledger))
data=read(private/"SETTLED.json")
def value(u,a,b):
    return data["grades"].get(links.get((u,a,b)))
common=[u for u in uids if all(value(u,a,b) is not None for a in arms for b in bindings)]
summary={}
for a in arms:
    summary[a]={b:dict(total=sum(value(u,a,b) for u in common),perfect=sum(value(u,a,b)==5 for u in common),
                       valid=sum(value(u,a,b) is not None for u in uids)) for b in bindings}
    summary[a]["purpose_vs_query"]=dict(Counter("higher" if value(u,a,"purpose")>value(u,a,"query") else "lower" if value(u,a,"purpose")<value(u,a,"query") else "tie" for u in common))
print(json.dumps(dict(assigned=len(uids),logical_available=len(links),common=len(common),summaries=summary,
                      distinct=len(jobs),reused=len(reused),new_statuses=Counter(r["status"] for r in data["ledger"]),
                      reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"]),
                      unknown_usage=sum(not r.get("usage") for r in data["ledger"])),indent=2))
