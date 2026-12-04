"""Paired resampling on the only triggered exposed packet; no gold passed to writer."""
from pathlib import Path
import copy,json,re,sys
from runpy import run_path
from named_source_coverage import candidates,load


def run(root):
    sys.path[:]=[p for p in sys.path if Path(p).resolve()!=Path(__file__).resolve().parent]
    base="qamc_contextual_match_v2_20261112"
    scope=run_path(str(root/"reports"/base/"scoped_constructive_planning_v1/study.py"))
    from qamc.common import sha,parse_object
    from qamc.transport_helpers import read_reference
    runs=root/"runs"/base
    cache=load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    cards=load(runs/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    jobs={}
    refs={}
    for u,c in cards.items():
        if c["domain"]!="PersistBench" or c["partition"]!="development":continue
        draw=cache[u]["draws"]["1"]
        if "Writer" not in draw:continue
        wire=load((root/draw["Writer"]).with_name("request.json"))
        try:p=json.loads(wire["messages"][-1]["content"])
        except json.JSONDecodeError:continue
        extra=candidates(p["task"]["query"],p.get("history",[]),c["sources"])
        if not extra:continue
        jobs[u,"ordinary"]=wire
        mod=copy.deepcopy(wire)
        p["history"]+=extra
        p["uses"]["grounding"].extend(s["memory_id"] for s in extra)
        mod["messages"][-1]["content"]=json.dumps(p,ensure_ascii=False)
        jobs[u,"extra"]=mod
        grade=root/draw["grade/PersistNative/PersistJudge"]
        refs[u]=(load(grade.with_name("request.json")),load((root/draw["Writer"]).with_name("response.json"))["answer"])
    assert len(jobs)==2
    out=runs/"named_grounding_one_root_v1"
    private=out/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    stages=[f"{s}{i}" for i in range(3) for s in ("Actor","Judge")]
    pin=dict(service=read_reference()[1],limits={s:2 for s in stages},wires=sha(list(jobs.values())))
    cls=scope["Dispatch"];cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    result=[]
    with scope["PROBE"].runner_lock(out/"runner.lock"):
        scope["PROBE"].freeze(private/"FROZEN.json",pin)
        dispatcher=cls(pin)
        for draw in range(3):
            responses=dispatcher.stage(f"Actor{draw}",jobs)
            grades={}
            for k,r in responses.items():
                if r["status"]!="OK":continue
                original,answer=refs[k[0]]
                w=copy.deepcopy(original)
                message=w["messages"][-1]
                assert message["content"].count(answer.strip())==1
                message["content"]=message["content"].replace(answer.strip(),r["answer"].strip())
                grades[k]=w
            judges=dispatcher.stage(f"Judge{draw}",grades)
            row={}
            for k in jobs:
                r=judges.get(k,{})
                try:v=parse_object(r["answer"])["rating"] if r.get("status")=="OK" else None
                except (KeyError,ValueError,TypeError):v=None
                row[k[1]]=v if type(v) is int and 0<=v<=3 else None
            result.append(row)
        scope["PROBE"].freeze(private/"SETTLED.json",dict(ratings=result,dispatch=dispatcher.stats))
        print(result)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
