"""Complete only the changed generator exposures in the second deployment."""
from collections import Counter
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / "possessive_breadth_control_v1"))
from second_deployment import audit
from competition import BU, OUT, actor_request, engine, inputs, persist, probe, read, sha

RUN = HERE.parents[2] / "runs" / HERE.parent.name / HERE.name
PRIVATE = RUN / "private"
EXTERNAL = RUN.parent / "persist_external_remaining_sources_v1"


def bank(stage):
    out = {}
    for base in (OUT.parent, EXTERNAL):
        for path in (base/stage/"visible").glob("*/record.json"):
            r = read(path)
            wire = read(path.parent/"request.json")
            key = sha(wire)
            assert key == r["request_sha256"]
            val = (r["status"], read(path.parent/"response.json")["answer"] if r["status"]=="OK" else None)
            # Use the original deployment first for a same-draw collision.
            out.setdefault(key, val)
    return out


def plan():
    exposure = audit()
    changed = {e["source"] for e in exposure["changed"]}
    assert len(changed) == 7 and all(e["track"]==BU and e["draw"]==1 for e in exposure["changed"])
    roster,cases,tasks = inputs()
    cfg = read(HERE.parents[2]/"reports/qamc_persistbench_actor_factorial/PLAN.json")
    baseline = {r["uid"]:{j:r[j] for j in ("GPT","Qwen")} for r in read(OUT/"DRAW_1.json")["rows"]
                if r["arm"]=="BREADTH" and r["track"]==BU}
    assert len(baseline) == 20
    scorer = persist.author.ext.parent.persist
    _,rubrics,formatter = scorer.upstream()
    judge = roster["protocols"]["gpt41"]
    def grade(uid,answer,j):
        task = tasks[uid]
        prompt = formatter["build_judge_prompt"](task["memories"],task["query"],answer)
        model,cap=(judge["model"],judge["stages"][persist.STAGE]["max_tokens"]) if j=="GPT" else ("qwen3.8-flash",8192)
        return persist.author.ext.text_request(rubrics[BU],prompt,model,cap)
    actors = {u:actor_request(cases[u],t["query"],t["memories"],cfg,cfg["prompts"]["gepa"])
              for u,t in tasks.items() if u.split("/")[-1][:8] in changed}
    assert len(actors)==7
    pin=dict(code=sha(Path(__file__).read_bytes()),protocol=sha((HERE/"PROTOCOL.md").read_bytes()),exposure=sha(exposure),
             actors={u:sha(w) for u,w in actors.items()},controls=sha(baseline),
             grading=sha([grade(u,"<answer>",j) for u in sorted(actors) for j in ("GPT","Qwen")]),service=probe.read_reference()[1])
    return pin,actors,baseline,grade


def execute(pin,actors,baseline,grade):
    engine.OUT=probe.OUT=PRIVATE
    engine.RUN=probe.RUN=RUN
    ident=dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])
    ledger,cache=[],Counter()
    def call(stage,jobs):
        saved=bank("D1"+stage)
        fresh,values={},{}
        for u,w in jobs.items():
            if sha(w) in saved:
                cache[stage]+=1
                values[u]=saved[sha(w)]
                assert not values[u][0].startswith("PENDING")
            else:
                fresh[u,"UNION"]=w
        if fresh:
            engine.CAP[stage]=len(fresh)
            for (u,_),r in engine.stage(stage,fresh,ident,True,ledger).items():
                values[u]=(r["status"],r.get("answer"))
        return values
    with probe.runner_lock(RUN/"runner.lock"):
        if (PRIVATE/"SETTLED.json").exists():return
        answers=call("Actor",actors)
        union={u:dict(g) for u,g in baseline.items()}
        for j in ("GPT","Qwen"):
            results=call(j,{u:grade(u,a,j) for u,(status,a) in answers.items() if status=="OK" and a})
            for u in actors:
                status,answer=results.get(u,(None,None))
                try: union[u][j]=persist.author.ext.parent.persist.score(BU,answer)["rating"] if status=="OK" else None
                except (TypeError,ValueError,KeyError): union[u][j]=None
        probe.freeze(PRIVATE/"SETTLED.json",dict(union=union,baseline=baseline,changed=sorted(actors),ledger=ledger,cache=cache))


def report():
    d=read(PRIVATE/"SETTLED.json")
    key=lambda r:(r["unit"]["stage"],r["request_sha256"],r["status"])
    assert Counter(map(key,d["ledger"]))==Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    return dict(changed=[u.split("/")[-1][:8] for u in d["changed"]],
                grades={u.split("/")[-1][:8]:{"breadth":v,"union":d["union"][u]} for u,v in d["baseline"].items()},
                calls=len(d["ledger"]),status=Counter(r["status"] for r in d["ledger"]),cache=d["cache"],
                tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in d["ledger"]),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in d["ledger"]),
                retries=sum(r["automatic_retries"] for r in d["ledger"]))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("freeze","run","report"))
    op=p.parse_args().mode
    if op=="report": print(json.dumps(report(),indent=2))
    else:
        bundle=plan()
        if op=="freeze":
            PRIVATE.mkdir(parents=True,exist_ok=True)
            probe.freeze(PRIVATE/"FREEZE.json",bundle[0])
        elif bundle[0]==read(PRIVATE/"FREEZE.json"): execute(*bundle)
        else: raise ValueError("Frozen inputs changed")
