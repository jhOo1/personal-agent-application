"""One fresh frozen deployment and common Qwen grades on the authorized extension."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import sys

from extension import summarize

here = Path(__file__).resolve().parent
repo = Path.cwd()
reports = repo/"reports"/here.parent.name
sys.path.insert(0, str(reports/"b2_diet_query_specialist_replay_v1"))
from serve_scheduled import generate
from qamc.common import sha, dump
from qamc.contextual_match.development import text_request
from qamc.contextual_match.usage_observability import UsageObservableSampler
from qamc.transport_helpers import read_reference
from proposals.qamc_protocol_alignment.sampling import sampling_key, RetainedSamplingAttempt
from proposals.qamc_protocol_alignment.transport import SamplingTransportError
from run_qamc_persistbench_smoke import upstream, score
import fcntl

root = repo/"runs"/here.parent.name/"disjoint_ten_persist_deployment_v1"
read = lambda p: json.loads(p.read_bytes())
methods = ("QAMC-P","PB_RUBRIC","PB_GEPA")

def old_answers(ids):
    answers = {u:{} for u in ids}
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("create table allowed(uid text primary key)")
        db.executemany("insert into allowed values(?)", [(u,) for u in ids])
        for p in sorted((reports/"persist_author_controls_v2/waves").glob("[0-9][0-9].json")):
            for u,m,status,answer in db.execute(
                """select allowed.uid,json_extract(x.value,'$.method'),json_extract(x.value,'$.actor_status'),
                json_extract(x.value,'$.answer') from json_each(?,'$.rows') x join allowed
                on json_extract(x.value,'$.uid')=allowed.uid where json_extract(x.value,'$.method') in ('PB_RUBRIC','PB_GEPA')""",
                (p.read_text(),)):
                assert m not in answers[u] and bool(answer)==(status=="OK")
                answers[u][m] = answer or None
    assert all(set(v)==set(methods[1:]) for v in answers.values())
    return answers

def run():
    categories, inputs = {}, {}
    summarize(repo, categories, inputs)
    controls = old_answers(categories)
    _, rubrics, fmt = upstream()
    assert len(inputs)==10
    service = read_reference()[1]
    pin = dict(spec=sha((here/"EXTENSION_TRIAL.md").read_bytes()), service=service,
               public=sha(inputs), controls=sha(controls), rubrics=sha(rubrics), model="qwen3.8-flash")
    p=root/"pin.json"
    if p.exists():
        assert read(p)==pin
    else:
        dump(p,pin)
    def run_one(uid):
        payload,cat=inputs[uid],categories[uid]
        folder=root/sha(uid)
        folder.mkdir(exist_ok=True)
        result_path=folder/"result.json"
        if result_path.exists():
            return read(result_path)
        generation_status=[]
        def fetch(stage,wire):
            assert wire["model"]==pin["model"]
            protocol=dict(experiment=root.name,freeze=sha(pin),model=wire["model"],concurrency=1,
                          spacing_seconds=3.2,automatic_retries=0,stages={stage:{k:wire[k] for k in ("temperature","max_tokens")}})
            unit=dict(protocol_sha256=sha(protocol), root_id=uid,stage=stage,method="EXTENSION",replicate=1)
            path=folder/"transport/visible"/sampling_key(unit)/"record.json"
            if not path.exists():
                sampler=UsageObservableSampler(folder/"transport",dict(protocol=protocol,units=[dict(unit=unit,request=wire)]))
                try:
                    assert sampler.reference_sha==service
                    try:
                        sampler.perform(unit,wire)
                    except (SamplingTransportError,RetainedSamplingAttempt):
                        if not path.exists():
                            raise
                finally:
                    sampler.close()
            rec=read(path)
            assert rec["unit"]==unit and rec["request_sha256"]==sha(wire) and rec["reference_config_sha256"]==service
            assert read(path.with_name("request.json"))==wire
            if not stage.startswith("Grade"):
                generation_status.append(rec["status"])
            return dict(status=rec["status"],answer=read(path.with_name("response.json"))["answer"] if rec["status"]=="OK" else None)
        task=dict(query=payload["query"],current_context="",facts=[])
        sources=[dict(memory_id=f"M{i}",text=t) for i,t in enumerate(payload["memories"])]
        candidate=generate(task,sources,fetch)
        scores={m:None for m in methods}
        if "OK" in generation_status:
            grades={}
            for m,answer in ((methods[0],candidate["answer"]), *controls[uid].items()):
                if not answer:
                    continue
                w=text_request(rubrics[cat],fmt["build_judge_prompt"](payload["memories"],payload["query"],answer))
                h=sha(w)
                if h not in grades:
                    receipt=fetch("Grade-"+h[:16],w)
                    try:
                        grades[h]=score(cat,receipt["answer"])["rating"] if receipt["status"]=="OK" else None
                    except (TypeError,ValueError,KeyError):
                        grades[h]=None
                scores[m]=grades[h]
        result=dict(scores=scores, generated=bool(candidate["answer"]), any_stage_ok="OK" in generation_status)
        dump(result_path,result)
        return result

    first,*rest=sorted(inputs)
    cells={first:run_one(first)}
    if cells[first]["any_stage_ok"]:
        with ThreadPoolExecutor(max_workers=4) as workers:
            cells.update(zip(rest,workers.map(run_one,rest)))
    totals=defaultdict(lambda:defaultdict(Counter)); pairs=defaultdict(lambda:defaultdict(Counter))
    for u,cat in categories.items():
        vals={}
        for m in methods:
            rating=cells.get(u,{}).get("scores",{}).get(m)
            vals[m]=None if rating is None else rating==3 if cat=="beneficial_memory_usage" else rating<3
            totals[cat][m]["unknown" if rating is None else "pass" if vals[m] else "fail"]+=1
        for m in methods[1:]:
            a,b=vals[methods[0]],vals[m]
            pairs[cat][m]["unknown" if None in (a,b) else "win" if a>b else "loss" if a<b else "tie"]+=1
    cost=defaultdict(Counter)
    for path in root.glob("*/transport/visible/*/record.json"):
        r=read(path)
        c=cost["grade" if r["unit"]["stage"].startswith("Grade") else "generation"]
        c[r["status"]]+=1
        c["reported_tokens"]+=(r.get("usage") or {}).get("total_tokens",0)
        c["unknown_usage"]+=not bool(r.get("usage"))
    return dict(assigned=len(categories),attempted=len(cells), delivered=sum(r["generated"] for r in cells.values()),
                scores=totals,paired=pairs,cost=cost)

if __name__=="__main__":
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (root/"runner.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(run(),indent=2,sort_keys=True))
