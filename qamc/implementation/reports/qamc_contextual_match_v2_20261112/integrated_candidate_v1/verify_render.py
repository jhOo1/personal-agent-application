"""Replay the integrated rendering candidate against actual development requests."""

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

from entry_render import base_generate, generate
from serve_compiled_letter import GUIDANCE, MARKER
from qamc.pa.core import digest


HERE = Path(__file__).resolve().parent


def check_replay():
    with redirect_stdout(StringIO()):
        base = run_path(str(HERE / "verify.py"))
    root, sha, read, cards, profiles, traces = (base[k] for k in ("root", "sha", "read", "cards", "profiles", "traces"))
    measured = {"archive": {}, "fresh": {}}
    for row in read(root/"benchpres_compiled_render_v1/private/RESULT.json")["rows"]:
        section = "fresh" if row["method"] == "fresh" else "archive"
        key = row["uid"] if section == "fresh" else (row["uid"], int(row["method"][-1]))
        measured[section][key] = row["answer"]

    invoked = Counter()
    for card in cards.values():
        task, sources = card["task"], card["sources"]
        key = sha([task,sources])
        trace = traces[key]
        def replay(generator):
            remaining = iter(trace)

            def submit(stage, wire):
                saved_stage, digest, received = next(remaining)
                assert stage == saved_stage and sha(wire) == digest
                return dict(received) if received is not None else {"status":"OK","answer":"Replay receipt."}

            result = generator(task, sources, submit, profiles.get(key))
            assert next(remaining,None) is None
            return result

        assert replay(generate) == replay(base_generate)
        invoked[card["domain"]] += 1

    # Check on actual delivered texts as well as the callback protocol above.
    sys.path.insert(0,str(HERE.parent/"integrated_letter_residuals_v1"))
    saved_policy = sys.modules.pop("policy", None)
    try:
        with redirect_stdout(StringIO()):
            archive = run_path(str(HERE.parent/"integrated_letter_residuals_v1/replay.py"))
    finally:
        sys.modules.pop("policy", None)
        if saved_policy is not None:
            sys.modules["policy"] = saved_policy
    config = archive["ctx"]
    prior = archive["texts"]
    changes = Counter()
    for (uid,repeat), answer in prior.items():
        task, sources = (cards[uid][k] for k in ("task","sources"))
        if uid not in config["compiled"] or uid in config["changed"]:
            continue
        wire = dict(config["compiled"][uid],temperature=1.0)

        def submit(stage, payload):
            assert stage == "Actor" and payload == wire
            return {"status":"OK","answer":answer}

        outcome = generate(task,sources,submit,profiles[sha([task,sources])])["answer"]
        expected = measured["archive"].get((uid,repeat), answer)
        assert outcome == expected
        changes["archive"] += outcome != answer

    plan = read(root / "benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    assert all(not case["independent_confirmation"] for case in plan["cases"])
    recent = {c["uid"]:c for c in plan["cases"] if c["uid"] not in config["roster"]}
    directory = root / "benchpres_fresh_external_extension_v1"
    output = read(directory / "private/RESULT.json")["rows"]
    receipts, layouts = {}, {}
    for stage, label in (("QAMCSelector","Selector"), ("LetterActor","Actor")):
        for path in (directory/stage/"visible").glob("*/record.json"):
            record = read(path)
            unit = record["unit"]
            if unit["method"] == "qamc":
                receipts[unit["root_id"],label] = (record,read(path.with_name("response.json"))["answer"])
    for j in plan["generation"].values():
        if j["unit"]["method"] == "PAPER_SELECTIVITY":
            layouts[j["unit"]["root_id"]] = j["request"]["messages"][0]["content"]
    for original in output:
        if original["method"] != "qamc":
            continue
        uid = original["uid"]
        case = recent[uid]
        public = read(Path(sys.argv[1]) / case["public_path"])
        assert digest(public) == case["public_hash"]
        task = dict(query=public["query"],facts=public["fixed_facts"],current_context=public["current_context"])
        sources = [{k:s[k] for k in ("memory_id","text")} for s in public["memories"]]
        suffix = "\n\n" + task["query"].replace(MARKER,GUIDANCE+MARKER,1)
        assert layouts[uid].endswith(suffix)
        profile = layouts[uid][:-len(suffix)]
        stages = {stage:receipt for (root_id,stage),receipt in receipts.items() if root_id == uid}

        def submit(stage, wire):
            record, answer = stages.pop(stage)
            assert record["request_sha256"] == sha(wire) and record["status"] == "OK"
            return {"status":"OK","answer":answer}

        result = generate(task,sources,submit,profile)
        assert not stages
        assert result["answer"] == measured["fresh"].get(uid,original["answer"])
        changes["fresh"] += result["answer"] != original["answer"]
        if uid in measured["fresh"]:
            actor, answer = receipts[uid,"Actor"]
            assert (uid,"Selector") not in receipts
            payload = dict(task=task,sources=sources,profile_text=profile)
            receipt = dict(stage="Actor",request_sha256=actor["request_sha256"],status="OK",answer=answer)
            call = subprocess.run(["bash",str(HERE/"run.sh"),sys.argv[1],"entry_render.py"],
                                  input=json.dumps(payload)+"\n"+json.dumps(receipt)+"\n",
                                  capture_output=True,text=True,check=True,timeout=15)
            wire, delivery = map(json.loads,call.stdout.splitlines())
            assert wire["request_sha256"] == actor["request_sha256"] == sha(wire["request"])
            assert delivery["result"]["answer"] == measured["fresh"][uid]
    assert changes == {"archive":4,"fresh":2}
    return dict(request_paths=invoked, measured_edits=changes, cli_edits=len(measured["fresh"]))


if __name__ == "__main__":
    print(json.dumps(check_replay(),sort_keys=True))
