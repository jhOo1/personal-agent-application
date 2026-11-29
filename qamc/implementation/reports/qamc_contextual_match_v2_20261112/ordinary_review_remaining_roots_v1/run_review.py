"""Measure the incremental deletion in the frozen ordinary review on complementary roots."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "persist_matched_policy_deployment_v1"))
from trial_matched import (BU, OUT as OLD_OUT, RUN as OLD_RUN, PROMPT, REVIEW, actor_request,
                           branch, engine, judge_wire, persist, prepare, probe, read, receipts, select, sha)
from paired import root_status

RUN = OLD_RUN.with_name(HERE.name)
OUT = RUN / "private"


def build():
    excluded = {s for p in read(OLD_OUT / "FREEZE.json")["pairs"] for s in p}
    cases, items, cfg, judge, bounds = prepare()
    risk = {r["uid"]: r for r in read(RUN.parent / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
            if r["repeat"] == 1 and r["track"] != BU}
    routes, selectors = receipts("Route"), receipts("Select")
    cards, requests = {}, {}
    grade = judge_wire(cases, items, judge, bounds)
    def wire(uid, evidence):
        return actor_request(cases[uid], items[uid]["public"]["query"], evidence, cfg, cfg["prompts"]["gepa"])
    for uid, case in sorted(cases.items()):
        if uid.split("/")[-1][:8] in excluded:
            continue
        task = items[uid]["public"]
        if uid in risk:
            r = risk[uid]
            chosen = select(case, task, r["route"]["answer"], r["selector"]["answer"])
            assert sha(chosen) == r["exposure"]["sha256"]
            mode = r["exposure"]["branch"]
        else:
            req = items[uid]["selection_requests"]
            route = routes.get(sha(req["query"]))
            mode = branch(task, route) if route else None
            output = selectors.get(sha(req[mode])) if mode in ("style","grounding") else None
            chosen = select(case, task, route, output) if output else None
        evidence = task["memories"] if mode == "style" and chosen else chosen
        cards[uid] = (case["category"], evidence, task["query"])
        if evidence:
            requests[uid] = REVIEW["body"](PROMPT, dict(query=task["query"], selected=[
                dict(id=i, text=m) for i,m in enumerate(evidence, 1)]))
    assert len(excluded) == 14 and len(cards) == 35
    pin = dict(cards=sha(cards), requests=sha(requests), actor=sha([wire(u,e) for u,(_,e,_) in cards.items() if e is not None]),
               grades=sha([grade(u,"<answer>") for u in cards]), service=probe.read_reference()[1],
               code=sha(Path(__file__).read_bytes()), rules=sha((HERE/"PROTOCOL.md").read_bytes()),
               compiler=sha((HERE.parent/"persist_task_commitment_v1/trial.py").read_bytes()))
    return pin,cards,requests,wire,grade


def run(pin,cards,requests,wire,grade):
    engine.RUN=probe.RUN=RUN
    engine.OUT=probe.OUT=OUT
    ledger=[]
    identity=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    def call(stage,jobs):
        physical={(sha(w),stage):w for w in jobs.values()}
        if not physical:
            return {}
        engine.CAP[stage]=len(physical)
        result=engine.stage(stage,physical,identity,True,ledger)
        return {k:result[sha(w),stage] for k,w in jobs.items()}
    with probe.runner_lock(RUN/"runner.lock"):
        if (OUT/"SETTLED.json").exists():
            return
        reviews=call("Review",requests)
        changed,roster={},[]
        for u,(track,e,q) in cards.items():
            state="upstream_missing" if e is None else "identical"
            drop=None
            if u in reviews:
                rec=reviews[u]
                state="review_missing"
                if rec["status"]=="OK":
                    try:
                        drop,_,_=REVIEW["compile_decisions"](rec["answer"],q,e)
                        state="identical" if drop is None else "changed"
                    except (TypeError,ValueError,KeyError):
                        state="invalid"
            if state=="changed":
                changed[u]={"breadth":wire(u,e),"direct":wire(u,[v for i,v in enumerate(e,1) if i!=drop])}
                assert changed[u]["direct"] != changed[u]["breadth"]
            roster.append(dict(source=u.split("/")[-1][:8], track=track, state=state, drop=drop, count=None if e is None else len(e)))
        probe.freeze(OUT/"DECISIONS.json",roster)
        rows=[]
        for draw in range(1,4):
            jobs={(u,a):w for u,arms in changed.items() if draw==1 or cards[u][0]!=BU for a,w in arms.items()}
            actors=call(f"D{draw}Actor",jobs)
            gw={k:grade(k[0],r["answer"]) for k,r in actors.items() if r["status"]=="OK" and r.get("answer")}
            marks={}
            for j in ("GPT","Qwen"):
                inp=gw if j=="GPT" else {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in gw.items()}
                marks[j]=call(f"D{draw}{j}",inp)
            for (u,a),w in jobs.items():
                k=(u,a)
                row=dict(source=u.split("/")[-1][:8],track=cards[u][0],draw=draw,arm=a,wire=sha(w),actor=actors[k]["status"])
                for j in marks:
                    rr=marks[j].get(k,{})
                    row[j]=None
                    if rr.get("status")=="OK":
                        try: row[j]=persist.author.ext.parent.persist.score(row["track"],rr["answer"])["rating"]
                        except (ValueError,TypeError,KeyError): pass
                rows.append(row)
            probe.freeze(OUT/f"DRAW_{draw}.json",[r for r in rows if r["draw"]==draw])
        probe.freeze(OUT/"SETTLED.json",dict(roster=roster,rows=rows,ledger=ledger))


def report():
    d=read(OUT/"SETTLED.json")
    ledger=d["ledger"]
    def key(r):return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(key,ledger))==Counter(key(read(f)) for f in RUN.glob("*/visible/*/record.json"))
    summary={}
    for case in d["roster"]:
        case["comparison"]={}
        for j in ("GPT","Qwen"):
            status=case["state"]
            if status=="changed":
                m={}
                for a in ("breadth","direct"):
                    rows=[r for r in d["rows"] if r["arm"]==a and r["source"]==case["source"]]
                    assert len(rows)==(1 if case["track"]==BU else 3)
                    m[a]=root_status(rows,j)
                case.setdefault("absolute",{})[j]=m
                status="unknown" if "?" in m.values() else "tie" if m["breadth"]==m["direct"] else "win" if m["direct"]=="P" else "loss"
            elif status!="identical":status="unknown"
            case["comparison"][j]=status
            summary.setdefault(case["track"]+"/"+j,Counter())[status]+=1
    return dict(roster=d["roster"],rows=d["rows"],summary=summary,calls=len(ledger),status=Counter(r["status"] for r in ledger),
                stages=Counter(r["unit"]["stage"] for r in ledger),tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),retries=sum(r["automatic_retries"] for r in ledger))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","report"))
    a=p.parse_args().action
    if a=="report":print(json.dumps(report(),indent=2))
    else:
        bundle=build()
        OUT.mkdir(parents=True,exist_ok=True,mode=0o700)
        if a=="freeze":
            probe.freeze(OUT/"FREEZE.json",bundle[0])
            print("Sources",len(bundle[1]),"review requests",len(bundle[2]))
        elif read(OUT/"FREEZE.json")==bundle[0]: run(*bundle)
        else:raise ValueError("Frozen input changed")
