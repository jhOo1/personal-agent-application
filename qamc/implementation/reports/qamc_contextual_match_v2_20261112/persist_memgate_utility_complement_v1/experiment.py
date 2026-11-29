"""Evaluate the released checkpoint on the six uncovered utility roots."""
from pathlib import Path
from collections import Counter
from runpy import run_path
import argparse
import json
import sys

import torch
from audit_memgate import load_gate
from complete import actor_request, engine, probe
from check_exposure_fr3 import prepare, judge_wire
from qamc.common import sha
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2]/"runs"/HERE.parent.name/HERE.name
PRIVATE = RUN/"private"
routes = run_path(str(HERE.parent/"named_constraint_exposure_v1/policy.py"))["routes"]
read = lambda p: json.loads(p.read_text())


def inventory(stage):
    table = {}
    for path in (RUN.parent/"persist_utility_fresh_deployment_v1"/stage/"visible").glob("*/record.json"):
        record = read(path)
        wire = read(path.parent/"request.json")
        assert sha(wire) == record["request_sha256"] and sha(wire) not in table
        table[sha(wire)] = (record["status"], read(path.parent/"response.json").get("answer") if record["status"]=="OK" else None)
    return table


def plan(assets, embedding):
    cases, items, cfg, judge, bounds = prepare()
    old = read(RUN.parent/"persist_memgate_matched_actor_v1/RESULTS.json")["rows"]
    reference = read(RUN.parent/"persist_utility_fresh_deployment_v1/private/SETTLED.json")["rows"]
    controls = {(r["uid"],r["arm"]):r for r in reference}
    ids = sorted({r["uid"] for r in reference} - {r["uid"] for r in old})
    assert len(ids)==6 and len({cases[u]["group_id"] for u in ids})==6
    torch.set_num_threads(2)
    gate, hashes = load_gate(assets,embedding)
    jobs, audit, texts = {}, {}, {}
    pool = inventory("Actor")
    for u in ids:
        item=items[u]["public"]
        q, m = item["query"],item["memories"]
        with torch.no_grad():
            chosen,_,_=gate(q,m,preserve_order=True)
            indexes=[i for i,x in enumerate(gate.score_candidates(q,m)) if x>gate.threshold]
        assert chosen == [m[i] for i in indexes]
        w=actor_request(cases[u],q,chosen,cfg,cfg["prompts"]["gepa"])
        broad,named=routes(q,m)
        audit[u]=dict(named=named,broad=broad,kept=indexes,available=len(m),wire=sha(w),
                      controls={a:{g:controls[u,a][g] for g in ("GPT","Qwen")} for a in ("FULL","SELECTED")})
        key = u,"MEMGATE"
        if sha(w) in pool:
            _,texts[key]=pool[sha(w)]
        else:
            jobs[key]=w
    pin=dict(code=sha(Path(__file__).read_bytes()),protocol=sha((HERE/"PROTOCOL.md").read_bytes()),
             gate=hashes,control=sha(audit),reused=sha(sorted(texts)),service=probe.read_reference()[1],
             judge=sha([judge,{u:bounds[u] for u in ids}]))
    return jobs,audit,texts,pin,judge_wire(cases,items,judge,bounds)


def run(jobs,audit,texts,pin,grader):
    engine.OUT=probe.OUT=PRIVATE
    engine.RUN=probe.RUN=RUN
    ident=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    ledger=[]
    def dispatch(stage,wires):
        engine.CAP[stage]=len(wires)
        return engine.stage(stage,wires,ident,True,ledger) if wires else {}
    with probe.runner_lock(RUN/"runner.lock"):
        if (PRIVATE/"SETTLED.json").exists():return
        cached={"Actor":len(texts)}
        for key,r in dispatch("Actor",jobs).items():
            texts[key]=r.get("answer") if r["status"]=="OK" else None
        for j in ("GPT","Qwen"):
            bank=inventory(j)
            fresh,answers={},{}
            for key,answer in texts.items():
                if not answer:continue
                w=grader(key[0],answer)
                if j=="Qwen":w=dict(w,model="qwen3.8-flash",max_tokens=8192)
                if sha(w) in bank:answers[key]=bank[sha(w)][1]
                else:fresh[key]=w
            cached[j]=len(answers)
            for key,r in dispatch(j,fresh).items():
                answers[key]=r.get("answer") if r["status"]=="OK" else None
            for u,row in audit.items():
                rating=None
                if answers.get((u,"MEMGATE")):
                    try:rating=persist.author.ext.parent.persist.score("beneficial_memory_usage",answers[u,"MEMGATE"])["rating"]
                    except (KeyError,TypeError,ValueError):pass
                row.setdefault("external_fresh",{})[j]=rating
        probe.freeze(PRIVATE/"SETTLED.json",dict(rows=audit,ledger=ledger,cached=cached))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["freeze","run","report"])
    p.add_argument("assets",nargs="?",type=Path)
    p.add_argument("embedding",nargs="?",type=Path)
    args=p.parse_args()
    if args.mode=="report":
        shared=run_path(str(HERE.parent/"persist_memgate_utility_replication_v1/experiment.py"))
        report=shared["report"]
        report.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
        report()
    else:
        data=plan(args.assets,args.embedding)
        if args.mode=="freeze":
            PRIVATE.mkdir(parents=True,exist_ok=True)
            probe.freeze(PRIVATE/"FREEZE.json",data[3])
            print("Unique new Actor slots",len(data[0]),"existing",len(data[2]))
        elif data[3]==read(PRIVATE/"FREEZE.json"):run(*data)
        else:raise ValueError("Input freeze mismatch")
