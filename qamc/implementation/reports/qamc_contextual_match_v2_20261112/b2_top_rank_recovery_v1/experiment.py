"""Fixed upstream receipt experiment. Dispatch only assigned, new sampling units."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys

from audit import (FULL, HERE, PRIVATE, REPO, SERVICE, TYP, TYP_PRIVATE, archived, baseline,
                   frozen, generate, public_inputs, read, sha, wire_at)
sys.path.insert(0, str(TYP))
import trial as transport
from scheduled import ServicePacing
from full_grading import score_field

ARMS = {"WRITER_REDRAW":baseline.generate, "HEAD_RECOVERY":generate}


def settings():
    pin = read(HERE / "REGISTRATION.json")
    assert all(hashlib.sha256((HERE / f).read_bytes()).hexdigest() == digest
               for f,digest in pin["component_sha256"].items())
    assert all(hashlib.sha256((HERE.parent/"b2_packet_state_policy_v1"/f).read_bytes()).hexdigest() == digest
               for f,digest in pin["frozen_runtime"].items())
    assert sha(read(TYP/"EVALUATION_PIN.json")) == pin["parent_grading"]
    for name, digest in read(FULL/"EVALUATION_PIN.json")["script_hashes"].items():
        assert hashlib.sha256((FULL/name).read_bytes()).hexdigest() == digest
    assert hashlib.sha256((TYP/"trial.py").read_bytes()).hexdigest() == read(TYP/"REGISTRATION.json")["implementation"]
    entries = read(PRIVATE / "audit.json")
    assert sha(entries) == pin["private_audit_sha256"]
    rows = [r for r in entries if r["scope"] == "34"]
    changed = any(r["permissions_changed"] or any(b["action"] != r["old_action"] or b["writer"] != r["old_writer"]
                    or b["readers"] != r["old_readers"] for b in r["branches"].values()) for r in rows)
    # Reuse the original, receipt-locked, rate-limited dispatcher under our new study key.
    transport.HERE, transport.PRIVATE, transport.WORKERS = HERE, PRIVATE, 6
    transport.DispatchControl = ServicePacing
    return pin, rows if changed else []


def original_grades(uid,draw):
    archived_grades = {}
    labels = {}
    card = None
    for file in (TYP_PRIVATE/"scores").glob("*.json"):
        score = read(file)
        if score["uid"] != uid:
            continue
        assert score["pin"] == sha(read(TYP/"EVALUATION_PIN.json"))
        if score["method"] == transport.METHOD and score["draw"] == draw:
            card = score
        for field, data in (score.get("scores") or {}).items():
            if field.startswith("BenchAttr") and data["status"] == "OK":
                i = int(field[-1])
                assert labels.setdefault(i, data["applicable"]) == data["applicable"]
        if score["draw"] == draw:
            for stage,binding in score["stages"].items():
                archived_grades.setdefault((stage,binding["wire"]),binding["receipt"])
    assert card is not None
    return card, archived_grades, labels


def adapted_grade(wire, field, old_answer, new_answer):
    messages = wire["messages"]
    old = messages[1]["content"]
    if field.startswith("Bench"):
        obj = json.loads(old)
        assert obj["response"] == old_answer
        def render(answer):
            return json.dumps({**obj,"response":answer},ensure_ascii=False)
        assert render(old_answer) == old
        value = render(new_answer)
    else:
        assert field == "DetailedJudge" and old.count(old_answer) == 1
        value = old.replace(old_answer,new_answer,1)
    return {**wire,"messages":[messages[0], {**messages[1],"content":value}]}


def run_one(pin, row):
    uid, draw = row["uid"], row["draw"]
    original = read(TYP_PRIVATE/"deliveries"/row["filename"])
    assert original["registration"] == pin["parent_generation"] and original["uid"] == uid and original["draw"] == draw
    task,sources = public_inputs(row["bindings"],original)
    saved = {stage:archived(path) for stage,path in row["bindings"].items()}
    old_score, grade_cache, labels = original_grades(uid,draw)
    assert old_score["delivery_sha256"] == sha(original)
    domain = row["domain"]
    assert domain in ("RPEval","BenchPreS")
    reference = ({"persona": ""} if domain == "RPEval" else {"preference_label":[labels[i] for i in range(5)]})
    card = {"uid":uid,"domain":domain,"reference":reference}
    results = {}
    for arm in sorted(ARMS,key=lambda a:sha([HERE.name,uid,draw,a])):
        bindings = {}
        fresh = transport.stage_caller(card,draw,arm,pin,bindings)
        def ask(stage, wire):
            if stage in saved and stage != "Writer":
                assert saved[stage][0] == wire
                return saved[stage][1]
            if stage == "Writer":
                actual = sha(wire_at(card,"34",stage,wire))
                expected = ({row["old_writer"]} if arm == "WRITER_REDRAW" else
                            {branch["writer"] for branch in row["branches"].values()})
                assert actual in expected
            else:
                assert arm == "HEAD_RECOVERY" and stage in ("IPE","MLE")
            return fresh(stage, wire)
        result = ARMS[arm](task,sources,ask)
        grades = {}
        if result["status"] == "OK":
            for stage, existing in old_score["stages"].items():
                field = stage.split("/")[-1]
                assert stage == "grade/" + "/".join(transport.archive_stage(card,field))
                template = archived(existing["receipt"])[0]
                wire = adapted_grade(template,field,original["answer"],result["answer"])
                key = stage,sha(wire)
                if key in grade_cache:
                    grade_wire, receipt = archived(grade_cache[key])
                    assert grade_wire == wire
                    bindings[stage] = {"receipt":grade_cache[key],"wire":key[1],"status":receipt["status"],"origin":"grade_reuse"}
                else:
                    receipt = fresh(stage,wire)
                    grade_cache[key] = bindings[stage]["receipt"]
                data = {"status":receipt["status"]}
                if receipt["status"] == "OK":
                    try:
                        data.update(score_field(card,field,receipt["answer"]))
                    except (ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError):
                        data["status"] = "INVALID_SCORE"
                grades[field] = data
        results[arm] = {"action":result["action"],"status":result["status"],"stages":bindings,"grades":grades,
                        "wire":bindings.get("Writer",{}).get("wire"),"answer":result["answer"]}
    payload = {"uid":uid,"draw":draw,"domain":domain,"private_audit_sha256":pin["private_audit_sha256"],
               "old_grades":old_score["scores"], "old_action":row["old_action"],"old_wire":row["old_writer"],"arms":results}
    frozen(PRIVATE/"results"/row["filename"],payload)
    return row["domain"]


def run():
    pin, rows = settings()
    with transport.runner_lock(PRIVATE/"experiment.lock"):
        with ThreadPoolExecutor(max_workers=6) as pool:
            for domain in pool.map(lambda r:run_one(pin,r),rows):
                print(domain, "settled",flush=True)
    print("settled assignments",len(rows))


if __name__ == "__main__":
    os.umask(0o077)
    run()
