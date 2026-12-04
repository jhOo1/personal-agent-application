"""Audit requested/returned grader aliases, exact frame equality and delivered answer binding."""
from collections import Counter
from pathlib import Path
import json

here = Path(__file__).resolve().parent
root = here.parents[2] / "runs" / here.parent.name
correct = root / "qamc_p_fixed_writer_qwen_grading_v1"
original = root / "qamc_p_fixed_writer_history_v1"
independent = root / "qamc_p_fixed_writer_history_v1_independent"

def load(path):
    return json.loads(path.read_bytes())

def physical(run, stage):
    for path in sorted(run.glob(f"{stage}*/visible/*/record.json")):
        record=load(path)
        unit=record["unit"]
        if unit["stage"].split("_independent_")[0]!=stage:
            continue
        key=unit["root_id"], unit["method"]
        wire=load(path.with_name("request.json"))
        response=load(path.with_name("response.json")) if record["status"]=="OK" else {}
        yield key, wire, record, response

answers={}
for run in (original,independent):
    for key,wire,rec,response in physical(run,"Writer"):
        assert key not in answers and wire["model"]=="qwen3.8-flash"
        answers[key]=response.get("answer")
assert len(answers)==116 and sum(a is not None for a in answers.values())==114
done=load(correct/"private/SETTLED.json")
used,stages,cost,unknown,parse = Counter(),Counter(),Counter(),Counter(),Counter()
for stage,grades in done["grades"].items():
    old={}
    for run in (original,independent,root/"cold_specialist_completion_v1",root/"cold_specialist_bypass_v1"):
        for key,wire,rec,response in physical(run,stage):
            assert wire["model"]=="gpt-4.1" and response.get("model")=="gpt-4.1"
            old.setdefault(key,[]).append(wire)
    seen=set()
    for key,wire,rec,response in physical(correct,stage):
        assert key not in seen
        seen.add(key)
        assert wire["model"]=="qwen3.8-flash"
        assert dict(wire,model="gpt-4.1") in old[key]
        if key[1]!="COLD":
            answer=answers[key]
            assert answer and sum(m["content"].count(answer) for m in wire["messages"])==1
        status=rec["status"]
        assert status!="PENDING_DELIVERY_UNKNOWN"
        if status=="OK":
            assert response["model"]=="qwen3.8-flash"
        uid,arm=key
        parse[stage+"/"+grades[uid][arm]["status"]]+=1
        used[arm]+=1
        stages[stage+"/"+status]+=1
        amount=(rec.get("usage") or {}).get("total_tokens")
        if amount is None:
            unknown[stage]+=1
        else:
            cost[stage]+=amount
    assert seen == {(u,a) for u, arms in grades.items() for a in arms}
assert used=={"COLD":10,"KEEP":112,"EMPTY":116}
print(json.dumps(dict(grade_units=stages,arms=used,parsed_grade_units=parse,reported_tokens=cost,
                      usage_unknown=unknown,additional_writer_requests=0),indent=2))
