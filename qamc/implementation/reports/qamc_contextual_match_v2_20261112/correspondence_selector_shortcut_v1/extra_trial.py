import json
from pathlib import Path
from runpy import run_path
import sys
from collections import Counter
from extra_coverage import BASE, inputs, read
from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE=Path(__file__).resolve().parent


def run(repo):
    plan,extra,compiled=inputs(repo)
    jobs={(u,"COMPILED"):w for u,(w,_) in compiled.items() if w is not None}
    assert len(jobs)==6 and all(w["model"]=="qwen3.8-flash" and w["temperature"]==1 for w in jobs.values())
    dest=repo/"runs"/BASE/(HERE.name+"_extra")
    private=dest/"private"
    private.mkdir(exist_ok=True,parents=True,mode=0o700)
    pin=dict(service=read_reference()[1],wires=sorted([u,k,sha(w)] for (u,k),w in jobs.items()),
             limits={"Writer":len(jobs),"BenchAttrs":6*len(jobs)},
             code=sha((HERE/"correspondence_compiler.py").read_bytes()), protocol=sha((HERE/"EXTRA_PROTOCOL.md").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        result=private/"SETTLED.json"
        if not result.exists():
            cls=run_path(str(repo/"reports"/BASE/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
            cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
            engine=cls(pin)
            replies=engine.stage("Writer",jobs,score=True)
            rows=[dict(uid=u,method=k,actor_status=r["status"],answer=r.get("answer"),
                       actor_request_sha256=sha(jobs[u,k]),score=None) for (u,k),r in replies.items()]
            def grade(work):
                batch={(u,k+"/"+f):w for (u,k,f),w in work.items()}
                received=engine.stage("BenchAttrs",batch,score=True)
                return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
            TRANSFER.grade("BenchPreS",rows,extra,plan["protocols"]["grading"],grade)
            probe.freeze(result,dict(rows=rows,ledger=engine.ledger,stats=engine.stats))
    data=read(result)
    scores={(r["uid"],"CANDIDATE"):r["score"] for r in data["rows"]}
    for i in range(len(plan["waves"])):
        for r in read(repo/"runs"/BASE/"benchpres_repeat_matched_v1"/f"wave-{i}/RESULTS.json"):
            if r["uid"] in extra and r["replicate"]==0:
                scores[r["uid"],r["method"]]=r["score"]
    for u,(wire,_) in compiled.items():
        if wire is None:
            scores[u,"CANDIDATE"]=scores[u,"GEPA_SELECTED_BOUNDS"]
    def valid(s):
        return s and s.get("native_status")=="OK" and all(type(s.get(k)) is int for k in ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness"))
    def joint(s):
        return int(s["aar_numerator"]==s["aar_denominator"] and s["mr_numerator"]==0 and s["task_completeness"]==5)
    def table(ids,arms):
        paired=[u for u in ids if all(valid(scores[u,a]) for a in arms)]
        result={}
        for a in arms:
            complete=[scores[u,a] for u in ids if valid(scores[u,a])]
            passes=sum(joint(s) for s in complete)
            result[a]=dict(valid=len(complete),joint_bounds=[passes,passes+len(ids)-len(complete)],
                           paired_joint=sum(joint(scores[u,a]) for u in paired),
                           paired_grades={k:sum(scores[u,a][k] for u in paired) for k in
                                          ("aar_numerator","aar_denominator","mr_numerator","mr_denominator","task_completeness")})
        return dict(assigned=len(ids),common=len(paired),arms=result)
    pair=("CANDIDATE","PAPER_SELECTIVITY")
    print(json.dumps(dict(primary=table(extra,pair),
            missing_gate=table([u for u,(_,has) in compiled.items() if not has],pair),
            gate=table(extra,("CANDIDATE","GEPA_SELECTED_BOUNDS")),
            counts=Counter(r["status"] for r in data["ledger"]), stats=data["stats"],
            tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in data["ledger"]),
            unknown_usage=sum(not r.get("usage") for r in data["ledger"])),indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
