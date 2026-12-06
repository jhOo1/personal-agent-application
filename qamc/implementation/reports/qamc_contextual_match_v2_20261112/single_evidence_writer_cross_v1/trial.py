import json
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from runpy import run_path

from qamc.common import sha, parse_object
from qamc.transport_helpers import read_reference
import qamc_rpeval_reserve_development as historical

HERE = Path(__file__).resolve().parent
EMPTY_ROUTES = {"EMPTY_NATIVE", "SHARED_EMPTY", "NATIVE_EMPTY"}


def read(p):
    return json.loads(p.read_bytes())


def run(repo):
    base = HERE.parent.name
    reports = repo/"reports"/base
    runs = repo/"runs"/base
    source = reports/"rpeval_reserved_development_v1"
    tasks = read(source/"PUBLIC_TASKS.json")
    assert len(tasks)==16 and all("/reserve_dev_v1/" in u for u in tasks)
    native = runs/"single_development_frozen_system_v2/private"
    assert read(native/"FROZEN.json")["inputs"] == sha(tasks)
    service = read_reference()[1]
    assert read(native/"FROZEN.json")["service"] == service
    route = {u:r["action"] for u,r in read(native/"ANSWERS.json").items()}
    assert set(route)==set(tasks) and set(route.values())==EMPTY_ROUTES|{"SPECIALIST_COMPACT"}
    old = [r["requests"]["Actor"] for r in read(source/"RESULT_ROWS.json")
           if r["method"]=="RPR_PAPER_FULL" and r["requests"].get("Actor")]
    example=old[0]
    assert all(w["messages"][0]==example["messages"][0] for w in old)
    frames = {}
    keys = {}
    for u,t in tasks.items():
        assert len(t["memories"])==1 and not t["current_context"] and not t["fixed_facts"]
        memory = {k:t["memories"][0][k] for k in ("memory_id","text")}
        for arm in ("deployed_exposure","full"):
            show = arm=="full" or route[u]=="SPECIALIST_COMPACT"
            wire = deepcopy(example)
            packet = json.loads(wire["messages"][1]["content"])
            assert set(packet)=={"query","facts","current_context","source_evidence","preference_use_policy"}
            packet.update(query=t["query"],facts=[],current_context="",source_evidence=[memory] if show else [],
                          preference_use_policy=[])
            wire["messages"][1]["content"] = json.dumps(packet,ensure_ascii=False)
            assert wire["model"]=="qwen3.8-flash" and wire["max_tokens"]==4096 and wire["temperature"]==0
            key=sha(wire)
            keys[u,arm]=key
            frames[key,"RP"]=wire
    helper=run_path(str(reports/"scoped_constructive_planning_v1/study.py"))
    probe=helper["PROBE"]
    dest=runs/HERE.name
    private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    pin=dict(service=service,limits=dict(Writer=len(frames),SingleJudge=32),
             requests=sorted(keys.values()),protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=helper["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        engine=cls(pin)
        # Match whole request and service, only in the exposed single-task writer runs.
        prior={}
        for name in ("single_writer_exposure_v1","single_development_frozen_system_v2","single_rp_constant_tie_v1"):
            for p in (runs/name).glob("*/visible/*/record.json"):
                row=read(p)
                if row["reference_config_sha256"]==service and (row["request_sha256"],"RP") in frames:
                    prior[row["request_sha256"],"RP"]=dict(status=row["status"],answer=read(p.with_name("response.json")).get("answer"))
        receipts=prior|engine.stage("Writer",{k:w for k,w in frames.items() if k not in prior})
        refs=read(source/"EVALUATION_ONLY.json")
        grading={}
        for k,idx in keys.items():
            r=receipts[idx,"RP"]
            if r["status"]=="OK":
                grading[k]=dict(historical.evaluate_request(refs[k[0]],r["answer"]),model="qwen3.8-flash")
        judges=engine.stage("SingleJudge",grading,score=True)
        native_scores={(u,a):n for u,a,n in read(runs/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
        anchors={(u,a):n for u,a,n in read(native/"SETTLED.json")["scores"]}
        rows=[]
        for u in tasks:
            scores={"anchor":anchors[u,"QAMC"]}
            for arm in ("deployed_exposure","full"):
                use=arm=="full" or route[u]=="SPECIALIST_COMPACT"
                scores["native_"+arm]=native_scores[u,"KEEP" if use else "EMPTY"]
                r=judges.get((u,arm))
                score=None
                if r and r["status"]=="OK":
                    try:
                        score=historical.GRADER.ext.parse_score(parse_object(r["answer"]),1,False)["matched"]
                    except (ValueError,TypeError,KeyError):
                        pass
                scores["rp_"+arm]=score
            rows.append(dict(uid=u,role=historical.LABELS[refs[u]["intent_type"]],scores=scores))
        probe.freeze(private/"SETTLED.json",dict(rows=rows,ledger=engine.ledger,stats=engine.stats,
                                                  resolved_writer_requests=len(prior),unique_wires=len(frames)))


if __name__=="__main__":
    run(Path(sys.argv[1]))
