"""Grade four fixed utility answers under identical recorded requests."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path
import json, sys

HERE = Path(__file__).resolve().parent
prior=run_path(str(HERE.parent/"b2_candidate_persist_fr3_v1/trial.py"))
study,probe,receipt=prior["study"],prior["probe"],prior["receipt"]
base=study.ROOT/HERE.name/"private"
cards,_,_,_=prior["read_panel"]()
targets={}
for path in (base/"transport/visible").glob("*/record.json"):
    record=study.read(path)
    unit=record["unit"]
    uid=unit["root_id"]
    if cards[uid]["stratum"]!="beneficial_memory_usage" or unit["stage"]!="named_PersistNative/PersistJudge":
        continue
    wire=study.read(path.with_name("request.json"))
    assert record["status"]=="OK" and record["request_sha256"]==study.sha(wire)
    original=json.loads(study.read(path.with_name("response.json"))["answer"])
    targets[uid,unit["replicate"]]=(wire,original["rating"])
assert len(targets)==4
private=base/"fixed_grades"
private.mkdir(exist_ok=True)
reg=study.read(base/"FROZEN.json")
reg=dict(reg,protocol=study.sha((HERE/"FIXED_GRADE_PROTOCOL.md").read_text()),payloads=study.sha([study.sha(w) for k,(w,_) in sorted(targets.items())]))
receipt.__globals__.update(PRIVATE=private,HERE=HERE,ARM="FIXED_GRADE")
receipt.__globals__["SamplingTransportError"]=probe.UsageObservableSampler.__mro__[1]._send.__globals__["SamplingTransportError"]


def evaluate(job):
    uid,draw,index=job
    reply,_=receipt(uid,index,"FixedGrade"+str(draw),targets[uid,draw][0],reg,"--live" in sys.argv)
    if reply["status"]=="OK":
        try:
            rating=json.loads(reply["answer"])["rating"]
        except (ValueError,KeyError,TypeError):
            return None
        if type(rating) is int and 1<=rating<=3:
            return rating
    return None


with probe.runner_lock(private/"runner.lock"):
    probe.freeze(private/"REGISTRATION.json",reg)
    jobs=[(*k,i) for k in sorted(targets) for i in (2,3)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        grades=dict(zip(jobs,pool.map(evaluate,jobs),strict=True))
    rows=[dict(book="David" in cards[u]["task"]["query"],writer_draw=d,
               ratings=[targets[u,d][1],grades[u,d,2],grades[u,d,3]]) for u,d in sorted(targets)]
    records=[study.read(p) for p in (private/"transport/visible").glob("*/record.json")]
    from collections import Counter
    result=dict(rows=rows,statuses=Counter(r["status"] for r in records),known_tokens=sum((r["usage"] or {}).get("total_tokens",0) for r in records),unknown_usage=sum(r["usage"] is None for r in records))
    probe.freeze(HERE/"FIXED_GRADES.json",result)
    print(json.dumps(result,indent=2))
