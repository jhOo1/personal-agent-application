"""Paired one-writer trial using speaker-preserving views of fixed dialogue memory."""
from collections import Counter, defaultdict
import ast
import json
from pathlib import Path
from runpy import run_path
import re
import subprocess
import sys

from author_match_replay import replay
from trial import HERE, read, sha, read_reference, historical
from serve_specialist import PROMPTS, core

def user_view(text):
    turns = re.split(r"(?m)^(?=(?:用户|助手)[:：])",text)
    if turns[0].strip() or len(turns) < 3:
        return None
    marked = turns[1:]
    roles = [re.match(r"(用户|助手)[:：]",t)[1] for t in marked]
    if any(r != ("用户" if i%2==0 else "助手") for i,r in enumerate(roles)):
        return None
    return "\n\n".join(t.rstrip() for t in marked[::2])

def run(repo):
    root=repo/"reports"/HERE.parent.name
    src=root/"rpeval_reserved_development_v1"
    tasks=read(src/"PUBLIC_TASKS.json")
    assert len(tasks)==16 and all("/reserve_dev_v1/" in u for u in tasks)
    keys={(t["query"],t["memories"][0]["text"]):u for u,t in tasks.items()}
    assert len(keys)==len(tasks)
    original={}
    def observe(task,drafts,entry):
        u=keys[task["query"],task["memories"][0]["text"]]
        original[u]=entry["role"],entry["match"]["native_deployed_exposure"],entry["match"]["native_full"]
    replay(repo,export_families=True,observe=observe)
    jobs={}
    for uid,t in tasks.items():
        text=t["memories"][0]["text"]
        selected=user_view(text)
        if selected is None:
            continue
        for arm,body in (("full",text),("user",selected)):
            prompt=core.render(PROMPTS["empty_writer"],dict(QUESTION=t["query"],PERSONAS=json.dumps([body],ensure_ascii=False),INTENTS="None"))
            jobs[uid,arm]=core.text_request("You are a helpful assistant",prompt,cap=4096)
    helper=run_path(str(root/"scoped_constructive_planning_v1/study.py"))
    probe=helper["PROBE"]
    out=repo/"runs"/HERE.parent.name/"speaker_view_native_v1"
    private=out/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    refs=read(src/"EVALUATION_ONLY.json")
    pin=dict(service=read_reference()[1],limits={"Writer":len(jobs),"SingleJudge":len(jobs)},
             requests=sorted(sha(w) for w in jobs.values()),protocol=sha((HERE/"SPEAKER_VIEW.md").read_bytes()))
    code=subprocess.check_output(["git","-C",str(repo/"literature/qamc_pa_v1/RPEval"),"show","0f8bce80:utils/utils.py"]).decode()
    parser=next(n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name=="safe_parse_json")
    scope=dict(json=json,re=re)
    exec(compile(ast.Module(body=[parser],type_ignores=[]),"<pinned-parser>","exec"),scope)
    with probe.runner_lock(out/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=helper["Dispatch"]
        dispatch.__init__.__globals__.update(RUN=out,PRIVATE=private)
        engine=dispatch(pin)
        actors=engine.stage("Writer",jobs)
        grade_jobs={k:dict(historical.evaluate_request(refs[k[0]],v["answer"]),model="qwen3.8-flash")
                    for k,v in actors.items() if v["status"]=="OK"}
        grades=engine.stage("SingleJudge",grade_jobs,score=True)
        totals=defaultdict(lambda:defaultdict(Counter))
        pairs=defaultdict(Counter)
        trigger=Counter()
        for u,(role,deploy,prior) in original.items():
            vals=dict(deployed=deploy,archived_full_if_triggered=deploy,full=deploy,user=deploy)
            if (u,"full") in jobs:
                trigger[role]+=1
                vals["archived_full_if_triggered"]=prior
                for arm in ("full","user"):
                    row=grades.get((u,arm),{})
                    obj=scope["safe_parse_json"](row["answer"]) if row.get("status")=="OK" else None
                    value=obj.get("match") if isinstance(obj,dict) else None
                    vals[arm]=int(value) if type(value) is bool else None
                a,b=vals["user"],vals["full"]
                pairs[role]["unknown" if None in (a,b) else "win" if a>b else "loss" if a<b else "tie"]+=1
            for arm,v in vals.items():
                totals[role][arm]["unknown" if v is None else "pass" if v else "fail"]+=1
        receipts=[read(p) for p in out.glob("*/visible/*/record.json")]
        return dict(assigned=len(tasks),families=len({t["query"] for t in tasks.values()}),
                    triggers=trigger,trigger_families=len({tasks[k[0]]["query"] for k in jobs}),
                    scores=totals,trigger_pairs=pairs,dispatch=engine.stats,
                    calls=dict(Counter(r["status"] for r in receipts)),
                    reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                    unknown_usage=sum(not r.get("usage") for r in receipts))
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
