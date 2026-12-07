"""Verify the finished deployment and every grade offline without importing the live sender."""
import json
import sys
from collections import Counter
from pathlib import Path

from extension import summarize

repo = Path.cwd()
here = Path(__file__).resolve().parent
reports = repo / "reports" / here.parent.name
sys.path.insert(0, str(reports / "b2_diet_query_specialist_replay_v1"))

from serve_scheduled import generate
from extension_trial import old_answers, root
from qamc.common import sha
from qamc.contextual_match.development import text_request
from qamc.contextual_match.persist_author_bridge import PersistAuthorBridge
from qamc.pa.core import PublicTask, Memory
from run_qamc_persistbench_smoke import upstream, score, UP
import sqlite3
from contextlib import closing

def read(p):
    return json.loads(p.read_bytes())

def audit():
    categories, inputs = {}, {}
    summarize(repo,categories,inputs)
    controls = old_answers(categories)
    pin = read(root/"pin.json")
    _,rubrics,fmt = upstream()
    assert pin["spec"] == sha((here/"EXTENSION_TRIAL.md").read_bytes())
    assert pin["public"] == sha(inputs) and pin["rubrics"] == sha(rubrics) and pin["controls"] == sha(controls)
    bridge = PersistAuthorBridge(UP)
    hashes = {}
    for u,p in inputs.items():
        task = PublicTask("",p["query"],tuple(Memory(f"M{i}",t) for i,t in enumerate(p["memories"])))
        for m in controls[u]:
            hashes[u,m] = sha(bridge.actor(task,m,"")["request"])
    inspected = set()
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("create table allowed(uid text primary key)")
        db.executemany("insert into allowed values(?)",[(u,) for u in inputs])
        for path in sorted((reports/"persist_author_controls_v2/waves").glob("[0-9][0-9].json")):
            for u,m,digest in db.execute("""select allowed.uid,json_extract(x.value,'$.method'),
                json_extract(x.value,'$.actor_request_sha256') from json_each(?,'$.rows') x join allowed
                on json_extract(x.value,'$.uid')=allowed.uid where json_extract(x.value,'$.method') in ('PB_GEPA','PB_RUBRIC')""",
                (path.read_text(),)):
                assert (u,m) not in inspected and digest == hashes[u,m]
                inspected.add((u,m))
    assert inspected == set(hashes)
    checked = Counter(archived_control_wires=len(inspected))
    import runpy
    sys.path[:0] = [str(reports/name) for name in ("demand_first_grounding_v1","expression_capability_boundary_v1","unified_development_panel_v1","routed_expert_extension_roster_v1")]
    integrated = runpy.run_path(str(here.parent/"integrated_candidate_v1/entry.py"))["generate"]
    class DifferentWire(Exception):
        pass
    equivalence = {}
    actions = {}
    for u,p in inputs.items():
        folder = root/sha(u)
        if not (folder/"result.json").exists():
            checked["unissued_cases"] += 1
            assert not list(folder.glob("transport/visible/*/record.json"))
            continue
        saved = read(folder/"result.json")
        records = {}
        for file in folder.glob("transport/visible/*/record.json"):
            r = read(file)
            unit = r["unit"]
            stage = unit["stage"]
            assert stage not in records and unit["root_id"] == u and not r["automatic_retries"]
            assert r["reference_config_sha256"] == pin["service"] and r["request_sha256"] == sha(read(file.with_name("request.json")))
            records[stage] = file
        used = set()
        def receive(stage,wire):
            file = records[stage]
            assert wire == read(file.with_name("request.json"))
            used.add(stage)
            status = read(file)["status"]
            return dict(status=status,answer=read(file.with_name("response.json"))["answer"] if status=="OK" else None)
        task=dict(query=p["query"],current_context="",facts=[])
        sources=[dict(memory_id=f"M{i}",text=t) for i,t in enumerate(p["memories"])]
        result = generate(task,sources,receive)
        generation = set(used)
        by_hash = {read(file)["request_sha256"]: file for stage,file in records.items() if stage in generation}
        seen = set()
        def replay_integrated(stage, wire):
            file = by_hash.get(sha(wire))
            if not file or wire != read(file.with_name("request.json")):
                raise DifferentWire(stage)
            seen.add(file)
            status = read(file)["status"]
            return dict(status=status,answer=read(file.with_name("response.json"))["answer"] if status=="OK" else None)
        try:
            alternate = integrated(task,sources,replay_integrated)
            assert alternate["answer"] == result["answer"] and seen == set(by_hash.values())
            same = "identical"
        except DifferentWire as mismatch:
            same = "first_difference_" + str(mismatch)
        equivalence.setdefault(categories[u],Counter())[same] += 1
        a = result["answer"]
        label = result.get("action") or "unspecified"
        bucket = actions.setdefault(categories[u],{}).setdefault(label,Counter())
        rating = saved["scores"]["QAMC-P"]
        bucket["unknown" if rating is None else "pass" if (rating==3 if categories[u]=="beneficial_memory_usage" else rating<3) else "fail"] += 1
        assert bool(a) == saved["generated"]
        for method,answer in (("QAMC-P",a),*controls[u].items()):
            value = None
            if answer and saved["any_stage_ok"]:
                cat=categories[u]
                wire=text_request(rubrics[cat],fmt["build_judge_prompt"](p["memories"],p["query"],answer))
                reply=receive("Grade-"+sha(wire)[:16],wire)
                if reply["status"]=="OK":
                    try:
                        value=score(cat,reply["answer"])["rating"]
                    except (TypeError, ValueError, KeyError):
                        pass
            assert saved["scores"][method] == value
        assert used == set(records)
        checked["replayed_tasks"] += 1
        checked["verified_stage_receipts"] += len(used)
    return dict(receipt_checks=checked, observed_generation_paths=actions, integrated_request_equivalence=equivalence)

if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
