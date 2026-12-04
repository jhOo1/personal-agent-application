"""Protocol-match saved native selector/writer answers to frozen single-task Qwen grades."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

import qamc_rpeval_reserve_development as historical
from qamc.common import sha, parse_object
from qamc.transport_helpers import read_reference

def read(p):
    return json.loads(p.read_bytes())

def run(root):
    base=root/"reports/qamc_contextual_match_v2_20261112"
    src=base/"rpeval_reserved_development_v1"
    tasks=read(src/"PUBLIC_TASKS.json")
    assert len(tasks)==16 and all("/reserve_dev_v1/" in u for u in tasks)
    refs=read(src/"EVALUATION_ONLY.json")
    rows=read(src/"RESULT_ROWS.json")
    module=run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    runs=module["CORE"].ROOT
    prior=runs/"single_development_frozen_system_v2"
    service=read_reference()[1]
    assert read(prior/"private/FROZEN.json")["service"]==service
    grades={(u,a):v for u,a,v in read(prior/"private/SETTLED.json")["scores"]}
    arms=("GOAL_EFFECT_GEPA","GEPA_SELECTED_BOUNDS")
    jobs={}
    labels={}
    for row in rows:
        uid,method=row["uid"],row["method"]
        assert uid in tasks
        assert labels.setdefault(uid,row["author_label"])==row["author_label"]
        if method in arms and row["statuses"].get("Actor")=="OK":
            jobs[uid,method]=dict(historical.evaluate_request(refs[uid],row["generation"]["Actor"]),model="qwen3.8-flash")
    reps={}
    links={k:reps.setdefault(sha(w),k) for k,w in jobs.items()}
    physical={k:jobs[k] for k in reps.values()}
    out=runs/"single_native_selector_grades_v1"
    private=out/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls=module["Dispatch"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    pin=dict(service=service, tasks=sha(tasks), wires=sha(sorted(reps)), limits={"SingleJudge":len(physical)})
    probe=module["PROBE"]
    with probe.runner_lock(out/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        old={}
        for folder in (prior,runs/"single_writer_exposure_v1"):
            for p in folder.glob("*/visible/*/record.json"):
                rec=read(p)
                h=rec["request_sha256"]
                if h in reps and rec["reference_config_sha256"]==service:
                    assert read(p.with_name("request.json"))==physical[reps[h]]
                    old[reps[h]]=dict(status=rec["status"],answer=read(p.with_name("response.json"))["answer"] if rec["status"]=="OK" else None)
        receipts=old|cls(pin).stage("SingleJudge",{k:v for k,v in physical.items() if k not in old})
        for key,rep in links.items():
            r=receipts[rep]
            try:
                grades[key]=historical.GRADER.ext.parse_score(parse_object(r["answer"]),1,False)["matched"] if r["status"]=="OK" else None
            except (TypeError,AttributeError,KeyError,ValueError):
                grades[key]=None
        methods=("QAMC","RP",*arms)
        joint=[u for u in tasks if all(grades.get((u,a)) in (0,1) for a in methods)]
        res=dict(assigned=16,logical=len(jobs),distinct=len(physical),previous_receipts=len(old),
                 common={s:dict(n=len(us),match={a:sum(grades[u,a] for u in us) for a in methods})
                    for s in ("All","A","B","C") for us in [[u for u in joint if s=="All" or labels[u]==s]]},
                 available={a:sum(grades.get((u,a)) in (0,1) for u in tasks) for a in methods})
        probe.freeze(private/"SETTLED.json",dict(summary=res,grades=[[*k,v] for k,v in grades.items()]))
        print(json.dumps(res,indent=2),flush=True)

if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
