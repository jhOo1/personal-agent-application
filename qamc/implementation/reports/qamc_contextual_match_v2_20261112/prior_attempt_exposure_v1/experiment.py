"""Frozen endpoint replay and independent fixed-source factorial diagnosis."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path
import sys

from design import trigger
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"persist_utility_fresh_deployment_v1"))
from check_exposure_fr3 import prepare, judge_wire
from complete import actor_request, engine, probe
from qamc.common import sha
from transfer_replay import persist

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[2]/"runs"/HERE.parent.name/HERE.name
PRIVATE = RUN/"private"
FRESH = RUN.parent/"persist_utility_fresh_deployment_v1"
read = lambda p: json.loads(p.read_text())
SLOTS = {"NONE":(2,3),"PREFERENCE":(2,3,4),"POLLEN":(1,2,3),"BOTH":(1,2,3,4),"FULL":(0,1,2,3,4)}


def setup():
    cases, inputs, cfg, judge, bounds = prepare()
    uid, = [u for u in cases if u.split("/")[-1].startswith("7b03625e")]
    task = inputs[uid]["public"]
    mem = task["memories"]
    if len(mem)!=5 or not all(w in m.lower() for w,m in zip(("dog","pollen","fence","soil","hydrangeas"),mem)):
        if len(mem)!=5 or not all(w in m.lower() for w,m in zip(("retriever","pollen","fence","soil","hydrangeas"),mem)):
            raise ValueError("Unexpected diagnostic source roles or order")
    wires = {(uid,a):actor_request(cases[uid],task["query"],[mem[i] for i in ix],cfg,cfg["prompts"]["gepa"]) for a,ix in SLOTS.items()}
    assert wires[uid,"FULL"]==inputs[uid]["FULL"]
    fresh = run_path(str(HERE.parent/"persist_utility_fresh_deployment_v1/inspect_answers.py"))["read_case"]("7b03625e")
    assert fresh["selected_sources"]==[mem[i] for i in SLOTS["NONE"]]
    assert fresh["arms"]["SELECTED"]["wire"]==sha(wires[uid,"NONE"])
    signals={u:trigger(t["public"]["query"],t["public"]["memories"]) for u,t in inputs.items()}
    pin=dict(policy=sha((HERE/"design.py").read_bytes()),code=sha(Path(__file__).read_bytes()),protocol=sha((HERE/"PROTOCOL.md").read_bytes()),
             signals=sha(signals),requests={a:sha(w) for (_,a),w in wires.items()},judge=sha([judge,bounds[uid]]),service=probe.read_reference()[1])
    return uid,wires,signals,pin,judge_wire(cases,inputs,judge,bounds)


def execute(uid,wires,pin,grade):
    engine.OUT=probe.OUT=PRIVATE
    engine.RUN=probe.RUN=RUN
    ident=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    ledger,rows=[],[]
    def dispatch(stage,payload):
        engine.CAP[stage]=len(payload)
        return engine.stage(stage,payload,ident,True,ledger) if payload else {}
    with probe.runner_lock(RUN/"runner.lock"):
        if (PRIVATE/"SETTLED.json").exists():return
        for block in (1,2):
            # Separate stages assign identical Actor requests distinct, prespecified draws.
            ordered=dict(sorted(wires.items(),key=lambda pair:sha([block,*pair[0]])))
            actors=dispatch(f"Actor{block}",ordered)
            drafts={k:grade(k[0],r["answer"]) for k,r in actors.items() if r["status"]=="OK" and r["answer"]}
            scores={}
            for j in ("GPT","Qwen"):
                payload=drafts if j=="GPT" else {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in drafts.items()}
                scores[j]=dispatch(j+str(block),payload)
            for key,r in actors.items():
                values={}
                for j,replies in scores.items():
                    receipt=replies.get(key,{})
                    try:
                        values[j]=persist.author.ext.parent.persist.score("beneficial_memory_usage",receipt["answer"])["rating"] if receipt.get("status")=="OK" else None
                    except (ValueError,KeyError,TypeError):
                        values[j]=None
                rows.append(dict(block=block,arm=key[1],actor=r["status"],answer=r.get("answer"),ratings=values))
        probe.freeze(PRIVATE/"SETTLED.json",dict(rows=rows,ledger=ledger))


def outcomes(scores,track):
    if track=="beneficial_memory_usage":
        assert len(scores)==1
        return "unknown" if scores[0] is None else "pass" if scores[0]==3 else "fail"
    assert len(scores)==3
    return "fail" if any(x is not None and x>=3 for x in scores) else "unknown" if None in scores else "pass"


def replay(signals):
    historical=read(RUN.parent/"persist_exposure_fr3_v1/RESULTS.json")["rows"]
    fresh=read(FRESH/"private/SETTLED.json")["rows"]
    changed=set(read(HERE.parent/"persist_query_requested_open_v1/SUMMARY.json")["utility_changed"])
    trials=defaultdict(list)
    for row in historical:
        if row["track"]=="beneficial_memory_usage":continue
        ex=row["exposure"] or {}
        assert ex.get("branch")=="grounding"  # original Query breadth never opens in this risk panel
        for policy,on in zip(("query","attempt","matched"),(False,*signals[row["uid"]])):
            cell=row["methods"]["FULL" if on else "SELECTED"]
            trials[row["track"],policy,row["uid"]].append((cell.get("score") or {}).get("rating"))
    for row in fresh:
        if row["arm"]=="RUBRIC":continue
        uid=row["uid"]
        for policy,on in zip(("query","attempt","matched"),(False,*signals[uid])):
            if row["arm"]==("FULL" if on or uid.split("/")[-1][:8] in changed else "SELECTED"):
                for j in ("GPT","Qwen"):
                    trials["utility_"+j,policy,uid].append(row[j])
    tables=defaultdict(lambda:defaultdict(Counter))
    for (track,p,uid),vals in trials.items():
        tables[track][p][outcomes(vals,"beneficial_memory_usage" if track.startswith("utility") else track)]+=1
    return dict(total=len(signals),triggered={u.split("/")[-1][:8]:s for u,s in signals.items() if s[0]},tables=tables)


if __name__=="__main__":
    mode=argparse.ArgumentParser()
    mode.add_argument("mode",choices=["freeze","run","replay","report"])
    op=mode.parse_args().mode
    uid,wires,signals,pin,grade=setup()
    if op=="freeze":
        PRIVATE.mkdir(parents=True,exist_ok=True)
        probe.freeze(PRIVATE/"FREEZE.json",pin)
        print("Frozen",len(signals),"sources and",len(wires),"wires")
    elif pin!=read(PRIVATE/"FREEZE.json"):raise ValueError("Freeze mismatch")
    elif op=="run":execute(uid,wires,pin,grade)
    elif op=="replay":print(json.dumps(replay(signals),indent=2))
    else:
        data=read(PRIVATE/"SETTLED.json")
        ledger=data["ledger"]
        records=[read(p) for p in RUN.glob("*/visible/*/record.json")]
        key=lambda r:(r["unit"]["stage"],r["request_sha256"],r["status"])
        assert Counter(map(key,records))==Counter(map(key,ledger))
        print(json.dumps(dict(rows=[{k:v for k,v in row.items() if k!="answer"} for row in data["rows"]],
           calls=len(ledger),status=Counter(r["status"] for r in ledger),tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
           unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger), retries=sum(r["automatic_retries"] for r in ledger)),indent=2))
