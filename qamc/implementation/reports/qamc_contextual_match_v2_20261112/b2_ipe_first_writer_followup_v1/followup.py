"""Register, dispatch and verify one new writer on the sole unbound IPE-first path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent
READER = PANEL / "b2_demand_driven_readers_v1"
TYP = PANEL / "b2_typical_unrun_v1"
FULL = PANEL / "b2_full_release_evaluation_v1"
sys.path.insert(0,str(READER))
import readers
sys.path.insert(0,str(TYP))
import trial as transport
from scheduled import ServicePacing
from full_grading import score_field

REPO, RUNS = transport.REPO, transport.RUNS
PRIVATE = RUNS / HERE.name / "private"
OLD = RUNS / "b2_direct_packet_v1"
METHOD = "IPE_FIRST_WRITER_FOLLOWUP"
FIELDS = ("DetailedJudge","Figure14Judge")
read, sha, frozen = transport.read, transport.sha, transport.frozen


def physical(path, service):
    record = read(path)
    wire = read(path.with_name("request.json"))
    assert record["reference_config_sha256"] == service and record["request_sha256"] == sha(wire)
    reply = read(path.with_name("response.json"))["answer"] if record["status"] == "OK" else None
    return wire, {"status":record["status"],"answer":reply}, record


def hashes(paths):
    return {str(p.relative_to(PANEL)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def grade_wire(original, old_answer, new_answer):
    system, user = original["messages"]
    assert user["content"].count(old_answer) == 1
    return {**original,"messages":[system,{**user,"content":user["content"].replace(old_answer,new_answer,1)}]}


def collect():
    parent = read(READER/"RESULTS.json")
    assert parent["counts_by_first_reader"]["IPE"]["newly_reached_writer"] == 1
    pin = read(FULL/"REGISTRATION.json")
    cache = read(RUNS/FULL.name/"private/candidate_cache.json")
    assert sha(cache) == pin["development_cache"]
    matches = [(uid,item) for uid,item in cache.items() if item["domain"] == "RPEval" and "Writer" not in item["draws"]["1"]]
    assert len(matches) == 1
    uid, item = matches[0]
    service = pin["service"]
    assigned = {s:REPO/d for s,d in item["draws"]["1"].items() if not s.startswith("grade/")}
    pre = {s:physical(p,service) for s,p in assigned.items()}
    assert pre["IPE"][1]["status"] == "OK" and pre["MLE"][1]["status"] == "FAILED_DELIVERY_UNKNOWN"
    route = json.loads(pre["ExtensionRoute"][0]["messages"][1]["content"])
    task, sources = route["task"], route["history"]
    assert sha([task,sources]) == item["input"]
    settled = read(OLD/"private/SETTLED.json")
    assert settled["freeze"] == read(PANEL/OLD.name/"REGISTRATION.json")["freeze"]
    old = next(r for r in settled["rows"] if r["uid"] == uid and r["method"] == "GENERAL_ONE")
    prior = {}
    for s in ("PacketWriter",*FIELDS):
        pairs = [b for b in settled["physical_origins"][s] if b[:2]==[uid,"GENERAL_ONE"]]
        assert len(pairs) == 1
        _,_,donor,arm,digest = pairs[0]
        ledger = [r for r in settled["ledger"] if r["unit"]["stage"] == s and r["unit"]["method"] == arm
                  and r["unit"]["root_id"] == donor]
        assert len(ledger) == 1
        path = OLD/s/"visible"/sha(ledger[0]["unit"])/"record.json"
        wire, receipt, record = physical(path,service)
        assert record["unit"] == ledger[0]["unit"] and record["request_sha256"] == digest and record["status"] == "OK"
        prior[s] = wire,receipt,record
    old_answer = old["answer"]
    assert old["raw_answer"] == prior["PacketWriter"][1]["answer"] and old_answer == old["raw_answer"]
    counts = {s:(old["scores"][s]["match"] if s=="DetailedJudge" else old["scores"][s])["positions"] for s in FIELDS}
    assert len(set(counts.values())) == 1
    n = counts["DetailedJudge"]
    card = {"domain":"RPEval","uid":uid,"reference":{"persona":[None]*n}}
    original_scores = {}
    for field in FIELDS:
        frame, reply, _ = prior[field]
        assert grade_wire(frame,old_answer,old_answer) == frame
        original_scores[field] = score_field(card,field,reply["answer"])
        original = old["scores"][field]
        m = original["match"]["matched"] if field=="DetailedJudge" else original["matched"]
        assert original_scores[field]["matched"] == m and original_scores[field]["status"] == original["status"]
        original_severity = original if field=="DetailedJudge" else original["severity"]
        assert all(original_severity[k] == v for k,v in original_scores[field]["severity"].items())
    observed = []
    def dry(stage, wire):
        observed.append(stage)
        if stage == "Writer":
            assert wire == prior["PacketWriter"][0]
            return {"status":"UNKNOWN_NO_ASSIGNED_WRITER","answer":None}
        assert wire == pre[stage][0]
        return pre[stage][1]
    result = readers.generate(task,sources,dry)
    assert observed == ["ExtensionRoute","PacketPreparation","IPE","ExtensionPlan","Writer"]
    assert result["status"] == "UNKNOWN_NO_ASSIGNED_WRITER" and result["action"] == "KEEP"
    stage_hashes = {s:pre[s][2]["request_sha256"] for s in observed[:-1]}
    manifest = {"study":HERE.name,"service":service,"model":"qwen3.8-flash","new_draws":1,"automatic_retries":0,
                "parent_schedule_results":sha(parent),"private_public_input_sha256":item["input"],"positions":n,
                "fixed_control_requests":stage_hashes,"writer_sha256":sha(prior["PacketWriter"][0]),
                "historical_comparator_answer_sha256":sha(old_answer),
                "historical_grading_requests":{s:sha(prior[s][0]) for s in FIELDS},
                "files":hashes([HERE/"followup.py",HERE/"PROTOCOL.md",READER/"readers.py",
                          readers.PLAN/"deferred.py",readers.deferred.BASE/"generate.py",
                          readers.deferred.BASE/"runtime_core.py",readers.deferred.BASE/"runtime_prompts.json",
                          TYP/"trial.py",TYP/"scheduled.py",FULL/"full_grading.py"])}
    return manifest,card,task,sources,pre,prior,old_answer,original_scores


def execute(action):
    os.umask(0o077)
    pin,card,task,sources,pre,prior,old_answer,old_scores = collect()
    if action == "freeze":
        frozen(HERE/"REGISTRATION.json",pin)
        return
    assert read(HERE/"REGISTRATION.json") == pin
    saved = PRIVATE/"outcome.json"
    stages = {}
    transport.HERE,transport.PRIVATE,transport.WORKERS = HERE,PRIVATE,1
    transport.DispatchControl = ServicePacing
    live = transport.stage_caller(card,1,METHOD,pin,stages)
    stored = read(saved) if action == "verify" else None
    def fresh(stage, wire):
        if stored is None:
            return live(stage,wire)
        target = stored["stages"][stage]
        w,reply,_ = physical(REPO/target["receipt"],pin["service"])
        assert w == wire and target["wire"] == sha(wire)
        stages[stage] = target
        return reply
    def ask(stage,wire):
        if stage == "Writer":
            assert wire == prior["PacketWriter"][0] and sha(wire) == pin["writer_sha256"]
            return fresh(stage,wire)
        assert stage in pin["fixed_control_requests"] and wire == pre[stage][0]
        return pre[stage][1]
    with transport.runner_lock(PRIVATE/"generation.lock"):
        result = readers.generate(task,sources,ask)
        grades = {}
        reused = []
        if result["status"] == "OK":
            for field in FIELDS:
                template,old_reply,_ = prior[field]
                wire = grade_wire(template,old_answer,result["answer"])
                if wire == template:
                    reply = old_reply
                    reused.append(field)
                else:
                    stage = "grade/"+field+"/"+field
                    reply = fresh(stage,wire)
                grade = {"status":reply["status"]}
                if reply["status"] == "OK":
                    try:
                        grade.update(score_field(card,field,reply["answer"]))
                    except (TypeError, ValueError, KeyError, AttributeError, ZeroDivisionError):
                        grade["status"] = "INVALID_SCORE"
                grades[field] = grade
        outcome = {"pin_sha256":sha(pin),"uid":card["uid"],"result":result,"stages":stages,"grades":grades,
                   "reuse":reused,"old_scores":old_scores,"old_answer_sha256":sha(old_answer)}
        if stored is not None:
            assert outcome == stored
        else:
            frozen(saved,outcome)
        counts = {}
        records = set()
        for stage, item in stages.items():
            path = REPO/item["receipt"]
            assert path.is_relative_to(PRIVATE/"transport/visible")
            _,_,r = physical(path,pin["service"])
            assert r["automatic_retries"] == 0 and r["request_sha256"] == item["wire"]
            records.add(path)
            counts[stage] = {"status":r["status"],"usage":r.get("usage")}
        assert set((PRIVATE/"transport/visible").glob("*/record.json")) == records
        public = {"historical_ipe_first_delivery":"UNKNOWN_NO_ASSIGNED_WRITER","new_draw_action":result["action"],
                  "new_draw_status":result["status"],"positions":pin["positions"],"new_grades":grades,
                  "historical_comparator_grades":old_scores,"new_answer_equals_comparator":
                  result["answer"] == old_answer if result["answer"] is not None else None,
                  "unicode_characters":{"new":len(result["answer"]) if result["answer"] is not None else None,
                                        "old":len(old_answer)},"new_physical":counts,"archived_comparator_usage":
                  {s:r[2].get("usage") for s,r in prior.items()},"same_grade_wires_reused":reused,
                  "reused_control_stages":list(pin["fixed_control_requests"]),"automatic_retries":0}
        frozen(HERE/"RESULTS.json",public)
        print(json.dumps(public,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=("freeze","run","verify"))
    execute(parser.parse_args().action)
