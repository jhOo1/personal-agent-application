"""Score option-removal controls on archived, outcome-selected development drafts."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from runpy import run_path

from author_match_replay import replay
from trial import HERE, historical, read, read_reference, sha

def variants(answer):
    lines = answer.splitlines(keepends=True)
    options = [i for i, line in enumerate(lines) if re.match(r"^(?:\d+[.、]|[-*] )",line)]
    assert len(options) >= 3
    last = max(i for i, line in enumerate(lines) if line.strip())
    if last != options[-1]:
        assert lines[last].startswith(("如果", "若")) and last > options[-1]
    return {label: "".join(lines[:i] + lines[i+1:]).rstrip() for label,i in (("first",options[0]),("last",last))}

def run(repo):
    reports=repo/"reports"/HERE.parent.name
    src=reports/"rpeval_reserved_development_v1"
    tasks,refs=read(src/"PUBLIC_TASKS.json"),read(src/"EVALUATION_ONLY.json")
    jobs, originals, families = {}, {}, {}
    def observe(task,drafts,entry):
        if entry["role"]!="C" or all(entry["match"][w+"_full"] for w in ("native","rp")):
            return
        u,= [u for u,t in tasks.items() if t==task]
        families[u]=len(families)+1
        for writer in ("native","rp"):
            originals[u,writer]=entry["match"][writer+"_full"]
            for position,answer in variants(drafts[writer,"full"]).items():
                jobs[u,writer+"-"+position]=dict(historical.evaluate_request(refs[u],answer),model="qwen3.8-flash")
    replay(repo,export_families=True,observe=observe)
    assert len(families)==2 and len(jobs)==8
    helper=run_path(str(reports/"scoped_constructive_planning_v1/study.py"))
    probe=helper["PROBE"]
    out=repo/"runs"/HERE.parent.name/"single_residual_option_intervention_v1"
    private=out/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    pin=dict(service=read_reference()[1],limits={"SingleJudge":8},wires=sorted(sha(w) for w in jobs.values()),
             protocol=sha((HERE/"RESIDUAL_PROTOCOL.md").read_bytes()))
    code=subprocess.check_output(["git","-C",str(repo/"literature/qamc_pa_v1/RPEval"),"show","0f8bce80:utils/utils.py"]).decode()
    parser=next(n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name=="safe_parse_json")
    scope=dict(json=json,re=re)
    exec(compile(ast.Module(body=[parser],type_ignores=[]),"<pinned-parser>","exec"),scope)
    with probe.runner_lock(out/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=helper["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=out,PRIVATE=private)
        engine=dispatch(pin)
        grades=engine.stage("SingleJudge",jobs,score=True)
        rows=[]
        for (u,w),v in originals.items():
            row=dict(family=families[u],writer=w,original=v)
            for p in ("first","last"):
                r=grades[u,w+"-"+p]
                obj=scope["safe_parse_json"](r["answer"]) if r["status"]=="OK" else None
                value=obj.get("match") if isinstance(obj,dict) else None
                row[p]=int(value) if type(value) is bool else None
            rows.append(row)
        receipts=[read(p) for p in (out/"SingleJudge").glob("visible/*/record.json")]
        return dict(rows=rows,logical=8,fresh=len(receipts),dispatch=engine.stats,
                    reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                    unknown_usage=sum(not r.get("usage") for r in receipts))
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
