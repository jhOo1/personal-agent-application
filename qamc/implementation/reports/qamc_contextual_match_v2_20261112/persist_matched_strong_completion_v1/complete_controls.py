"""Finish only uncovered reference exposures on the previous seven matched pairs."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "persist_matched_policy_deployment_v1"
sys.path.insert(0, str(OLD))

from trial_matched import (BU, OUT as OLD_OUT, RUN as OLD_RUN, actor_request, branch,
                           engine, judge_wire, persist, prepare, probe, read, receipts,
                           select, sha)
from paired import root_status, paired_category

RUN = OLD_RUN.with_name(HERE.name)
OUT = RUN / "private"
ARM_NAMES = ("selected", "rubric")


def build():
    prior = read(OLD_OUT / "SETTLED.json")
    refs = read(OLD_OUT / "COVERAGE_REFERENCE_SHA256.json")
    cases, items, cfg, judge, bounds = prepare()
    grade = judge_wire(cases, items, judge, bounds)
    routes, selections = receipts("Route"), receipts("Select")
    cached = defaultdict(dict)
    for row in prior["rows"]:
        key = row["source"], row["draw"]
        data = (row["actor"], row["GPT"], row["Qwen"])
        assert cached[key].setdefault(row["wire"], data) == data
    roster = {u.split("/")[-1][:8]:u for u in cases if u.split("/")[-1][:8] in refs}
    assert len(roster) == 14
    jobs, rows = {}, []
    for (src,draw), bank in sorted(cached.items()):
        uid = roster[src]
        item, case = items[uid], cases[uid]
        for arm in ARM_NAMES:
            h = refs[src][arm]
            k = src,draw,arm
            row = dict(source=src,draw=draw,track=case["category"],arm=arm,wire=h,origin="previous")
            if h in bank:
                row["actor"], row["GPT"], row["Qwen"] = bank[h]
            else:
                wire = item["RUBRIC"]
                if arm=="selected":
                    assert case["category"]==BU and draw==1
                    req, task = item["selection_requests"], item["public"]
                    route = routes[sha(req["query"])]
                    evidence = select(case, task, route, selections[sha(req[branch(task,route)])])
                    wire = actor_request(case,task["query"],evidence,cfg,cfg["prompts"]["gepa"])
                assert sha(wire)==h and wire["max_tokens"]==8192
                jobs[k]=wire
                row["origin"]="completion"
            rows.append(row)
    assert len(rows)==56 and Counter(k[2] for k in jobs)=={"rubric":28,"selected":3}
    pin = dict(pairs=prior["pairs"],rows=sha(rows), previous=sha(prior["rows"]), refs=sha(refs),
               new=[[*k,sha(w)] for k,w in jobs.items()], code=sha(Path(__file__).read_bytes()),
               rules=sha((HERE/"PROTOCOL.md").read_bytes()), service=probe.read_reference()[1],
               grades=sha([grade(roster[s],"<answer>") for s in sorted(roster)]))
    return pin,rows,jobs,roster,grade


def execute(pin,rows,jobs,roster,grade):
    engine.RUN=probe.RUN=RUN
    engine.OUT=probe.OUT=OUT
    ident=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    ledger=[]
    def stage(name, logical):
        # The three planned risk samples are different deployments even if their wire is identical.
        physical={(sha(w),f"draw-{k[1]}"):w for k,w in logical.items()}
        if not physical:
            return {}
        engine.CAP[name]=len(physical)
        results=engine.stage(name,physical,ident,True,ledger)
        return {k:results[sha(w),f"draw-{k[1]}"] for k,w in logical.items()}
    with probe.runner_lock(RUN/"runner.lock"):
        if (OUT/"SETTLED.json").exists():
            return
        # The shared transport can key caches by wire: use separate stage namespaces across draws.
        for draw in (1,2,3):
            answers=stage(f"D{draw}Actor",{k:w for k,w in jobs.items() if k[1]==draw})
            wires={k:grade(roster[k[0]],r["answer"]) for k,r in answers.items() if r["status"]=="OK" and r.get("answer")}
            grades={}
            for j in ("GPT","Qwen"):
                requests=wires if j=="GPT" else {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in wires.items()}
                grades[j]=stage(f"D{draw}{j}",requests)
            for row in rows:
                k=row["source"],row["draw"],row["arm"]
                if k not in answers:
                    continue
                row["actor"]=answers[k]["status"]
                for j in grades:
                    row[j]=None
                    r=grades[j].get(k,{})
                    if r.get("status")=="OK":
                        try: row[j]=persist.author.ext.parent.persist.score(row["track"],r["answer"])["rating"]
                        except (KeyError,ValueError,TypeError): pass
            probe.freeze(OUT/f"DRAW_{draw}.json",[r for r in rows if r["draw"]==draw])
        probe.freeze(OUT/"SETTLED.json",dict(rows=rows,ledger=ledger,pairs=pin["pairs"]))


def summarize():
    d=read(OUT/"SETTLED.json")
    prior=read(OLD_OUT/"SETTLED.json")
    ledger=d["ledger"]
    def key(r):
        return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(key,ledger))==Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    groups=defaultdict(list)
    for r in [*d["rows"],*prior["rows"]]:
        groups[r["source"],r["track"],r["arm"]].append(r)
    outcomes,counts,joint={},defaultdict(Counter),defaultdict(Counter)
    for (s,track,arm),g in groups.items():
        for j in ("GPT","Qwen"):
            val=root_status(g,j)
            outcomes[s,arm,j]=val
            counts[f"{arm}/{track}/{j}"][val]+=1
    arms=sorted({a for _,_,a in groups})
    for u,r in d["pairs"]:
        for a in arms:
            for j in ("GPT","Qwen"):
                vals=outcomes[u,a,j],outcomes[r,a,j]
                joint[f"{a}/{j}"]["F" if "F" in vals else "?" if "?" in vals else "P"]+=1
    comparisons={}
    for a in ("rubric","direct","memgate","breadth","surface"):
        totals=defaultdict(Counter)
        limits=defaultdict(lambda:[0,0])
        for s,track,arm in groups:
            if arm!="selected":continue
            for j in ("GPT","Qwen"):
                v,w=outcomes[s,arm,j],outcomes[s,a,j]
                idx=f"{track}/{j}"
                totals[idx][paired_category(v,w)]+=1
                limits[idx][0]+=int(v=="P")-int(w!="F")
                limits[idx][1]+=int(v!="F")-int(w=="P")
        comparisons[a]=dict(counts=totals,bounds=limits)
    return dict(rows=d["rows"],counts=counts,pairs=joint,selected_vs=comparisons,stages=Counter(r["unit"]["stage"] for r in ledger),
                status=Counter(r["status"] for r in ledger),calls=len(ledger),tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),retries=sum(r["automatic_retries"] for r in ledger))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","report"))
    action=p.parse_args().action
    if action=="report": print(json.dumps(summarize(),indent=2))
    else:
        bundle=build()
        OUT.mkdir(parents=True,exist_ok=True,mode=0o700)
        if action=="freeze": probe.freeze(OUT/"FREEZE.json",bundle[0])
        elif bundle[0]==read(OUT/"FREEZE.json"): execute(*bundle)
        else: raise ValueError("Frozen reference inputs changed")
