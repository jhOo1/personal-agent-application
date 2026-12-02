"""Match generation receipts to the candidate's two-track RPEval panel and full assignment."""
from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
import os
import sqlite3
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
if not os.getenv("QAMC_GENERATOR_REPLAY"):
    shell = HERE.parent / "b2_rpe_released_memadapter_v1/trial.sh"
    marker = 'script="$1/released_comparison.py"'
    assert shell.read_text().count(marker) == 1
    os.environ["QAMC_GENERATOR_REPLAY"] = str(Path(__file__).resolve())
    os.execvp("bash", ["bash", "-c", shell.read_text().replace(marker, 'script="$QAMC_GENERATOR_REPLAY"'), str(shell)])

with redirect_stdout(StringIO()) as replay_output:
    run = run_path(str(HERE / "verify_generator.py"))
assert json.loads(replay_output.getvalue()) == json.loads((HERE / "GENERATOR_REPLAY.json").read_text())
import inference_cost as costs
from packet_outcomes import native

rel, s = costs.rel, run["s"]
candidate = "CONSENSUS_EMPTY_NATIVE"
mem = s.read(rel.SETTLED)
pin = s.read(rel.PIN)
service = run["service"]
assert mem["freeze"] == s.sha(pin) == s.read(rel.REG)["freeze"] and pin["service"] == service
adapter = rel.MemAdapterBridge(rel.LIB)
assert {k:s.sha(v) for k,v in adapter.blobs.items()} == pin["blobs"]
mem_rows = {r["uid"]:r for r in mem["rows"] if r["method"] == rel.ARM}
ms = costs.RecordedStages(rel.RUN, mem)
rpe = {u:c for u,c in run["cards"].items() if c["domain"] == "RPEval"}
score = {}
both_stages = {candidate:defaultdict(list), rel.ARM:defaultdict(list)}
tracks = rel.TRACKS
for uid, c in rpe.items():
    pair = {rel.ARM:mem_rows[uid], candidate:run["rows"][uid,candidate]}
    grades = {t:{a:native(c,row,t) for a,row in pair.items()} for t in tracks}
    if any(value is None for track in grades.values() for value in track.values()):
        continue
    score[uid] = grades
    for stage,path in run["executed"][uid].items():
        both_stages[candidate][stage].append(path)
    task = rel.PublicTask("", c["task"]["query"], tuple(rel.Memory(m["memory_id"],m["text"]) for m in c["sources"]))
    prior = None
    for i, stage in enumerate(rel.NAMES[:3], 1):
        tag = f"Stage{i}"
        wire = rel.build_wire(adapter, task, tag, prior)
        path = ms.get(stage, uid, rel.ARM, s.sha(wire))
        reply = s.receipt(str(path), wire, service)
        assert reply["status"] == "OK"
        both_stages[rel.ARM][stage].append(path)
        if i < 3:
            prior = adapter.parse(task, tag, reply["answer"])
        else:
            assert reply["answer"].strip() == pair[rel.ARM]["answer"]

expected = s.read(HERE/"EXTERNAL.json")["RPEval"]["candidate_opponent_pairs"][rel.ARM]["common_across_tracks"]
assert len(score) == expected["tasks"] and len({rpe[u]["group"] for u in score}) == expected["groups"]
for t in tracks:
    for a in both_stages:
        marks = [g[t][a] for g in score.values()]
        assert [sum(v["primary"] for v in marks),sum(v["positions"] for v in marks)] == expected["scores"][t][a]["Match"]


def account(stages, reference_service=service):
    all_paths = [path for paths in stages.values() for path in paths]
    return {"total":costs.summarize(all_paths, reference_service),
            "by_stage":{stage:costs.summarize(paths, reference_service) for stage,paths in stages.items()}}


def rp_cost():
    # Some retained answers predate this formal execution archive. Do not
    # assign zero cost or borrow another sample for a missing physical origin.
    from terminal_appendix import references
    author = run_path(str(HERE.parent / "b2_rpe_author_aggregate_v1/replay.py"))
    legacy = author["original_rows"](rpe)
    refs, _ = references(rpe, service)
    rp = "RPR_PAPER_FULL"
    rp_service = "ff5a047b2917387a41829b5f9e4fbcfe410cf25470af62a5e9b1e691142fdb5c"
    eligible = {}
    for u,c in rpe.items():
        cells = {t:{candidate:native(c,run["rows"][u,candidate],t), rp:refs[t].get((u,rp))} for t in tracks}
        if all(v is not None for track in cells.values() for v in track.values()):
            eligible[u] = cells
    previous = s.read(HERE/"EXTERNAL.json")["RPEval"]["candidate_opponent_pairs"][rp]["common_across_tracks"]
    assert len(eligible) == previous["tasks"]
    for t in tracks:
        for arm in (candidate,rp):
            assert sum(v[t][arm]["primary"] for v in eligible.values()) == previous["scores"][t][arm]["Match"][0]
    parent = s.ROOT / "rpeval_formal_multi_coverage_v1/generation/execution"
    sql = """SELECT unit_key, unit_json, request_sha FROM samples
             WHERE json_extract(unit_json,'$.method')=?
             AND json_extract(unit_json,'$.root_id') IN (SELECT value FROM json_each(?))"""
    indexed = defaultdict(dict)
    with sqlite3.connect((parent/"samples.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        for key, unit_json, digest in db.execute(sql,(rp,json.dumps(list(eligible)))):
            unit = json.loads(unit_json)
            u,stage = unit["root_id"],unit["stage"]
            assert stage not in indexed[u]
            indexed[u][stage] = (digest,parent/"visible"/key/"record.json")
    stages = {candidate:defaultdict(list), rp:defaultdict(list)}
    complete, absent = [], defaultdict(int)
    for u in eligible:
        row = legacy[u]
        wanted = {**row.get("reader_requests", {}), "Actor":row["actor_request"]}
        matched = {}
        for stage in ("RPR_MLE", "RPR_IPE", "Actor"):
            wire = wanted.get(stage)
            slot = indexed[u].get(stage)
            if slot is None or wire is None:
                absent[stage] += 1
                continue
            h,path = slot
            assert s.sha(wire) == h
            assert wire["model"] == pin["model"]
            reply = s.receipt(str(path),wire,rp_service)
            saved = row["answer"] if stage == "Actor" else row["reader_responses"][stage]
            assert reply["status"] == "OK" and reply["answer"] == saved
            matched[stage] = path
        if len(matched) == 3:
            complete.append(u)
            for stage,path in matched.items():
                stages[rp][stage].append(path)
            for stage,path in run["executed"][u].items():
                stages[candidate][stage].append(path)
    return {"score_paired_tasks":len(eligible), "cost_paired_tasks":len(complete),
            "positions":sum(rpe[u]["positions"] for u in complete),
            "groups":len({rpe[u]["group"] for u in complete}), "missing_in_formal_archive":dict(absent),
            "matched_scores":{t:{arm:sum(eligible[u][t][arm]["primary"] for u in complete)
                                 for arm in stages} for t in tracks},
            "generation_service_hashes":{candidate:service,rp:rp_service},
            "inference":{arm:account(value,rp_service if arm == rp else service) for arm,value in stages.items()}}


by_domain = {}
for domain in ("RPEval","BenchPreS","PersistBench"):
    paths = defaultdict(list)
    for u,c in run["cards"].items():
        if c["domain"] == domain:
            for stage,path in run["executed"][u].items():
                paths[stage].append(path)
    by_domain[domain] = account(paths)
assert sum(r["total"]["logical"]["calls"] for r in by_domain.values()) == 1079
print(json.dumps({"new_cloud_calls":0, "candidate_full_assignment":by_domain, "rp_cost_comparison":rp_cost(), "joint_development":expected,
                  "joint_inference":{a:account(stages) for a,stages in both_stages.items()}},
                 indent=2,sort_keys=True))
