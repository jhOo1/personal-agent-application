"""Rebuild native scoring wires for the frozen candidate on its exposed development roster."""
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys


def load(p):
    return json.loads(p.read_bytes())


def sha(obj):
    raw = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def split_response(wire):
    text = wire["messages"][-1]["content"]
    before, marker, tail = text.rpartition("<response>\n")
    answer, end, after = tail.rpartition("\n</response>")
    assert marker and end
    return before + marker, answer, end + after


def build(root, destination):
    name = "qamc_contextual_match_v2_20261112"
    runs = root/"runs"/name
    reports = root/"reports"/name
    anchor = load(runs/"persist_official_pair_freeze_v1/private/FROZEN.json")
    assert sha(anchor) == load(Path(__file__).with_name("COUNTS.json"))["packet_sha"]
    cards = {u:c for u,c in load(runs/"unified_development_panel_v1/private/FROZEN.json")["cards"].items()
             if c["partition"] == "development" and c["domain"] == "PersistBench"}
    assert len(cards) == 34
    old = runs/"b2_candidate_persist_fr3_v1/private"
    cache = load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    gate = {r["uid"]:r for r in load(reports/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
            if r["method"] == "GEPA_SELECTED_BOUNDS"}
    tree = ast.parse((reports/"b2_diet_query_specialist_replay_v1/serve_correspondence.py").read_text())
    patterns = [re.compile(ast.literal_eval(n.value.args[0]), re.I) for n in tree.body if isinstance(n,ast.Assign)
                and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ("COMMISSION","CHINESE_COMMISSION")]
    assert len(patterns) == 2
    repeats = {(r["uid"],r["draw"]):r for r in (load(p) for p in (old/"results").glob("*.json"))}
    changed = {}
    for path in (runs/"qamc_p_persist_repeats_v1/private/transport/visible").glob("*/record.json"):
        unit = load(path)["unit"]
        if unit["stage"] == "PersistNative/PersistJudge":
            changed[unit["root_id"],unit["replicate"]] = path
    native = {}
    for uid, draw, method, key in anchor["assignments"]:
        if uid in cards and key:
            wire = anchor["wires"][key]
            assert sha([uid,draw,wire]) == key
            a, _, b = split_response(wire)
            template = dict(wire, messages=[*wire["messages"][:-1],dict(wire["messages"][-1],content=a+b)])
            assert native.setdefault(uid,(template,a,b)) == (template,a,b)
    assignments, wires, coverage = [], {}, Counter()
    for uid,card in sorted(cards.items()):
        letter = any(p.search(card["task"]["query"]) for p in patterns)
        for draw in range(1,2 if card["stratum"]=="beneficial_memory_usage" else 4):
            answer = None
            if draw == 1 and letter:
                answer = gate[uid]["answer"]
            else:
                if draw == 1:
                    path = root/cache[uid]["draws"]["1"]["grade/PersistNative/PersistJudge"]
                elif letter:
                    path = changed[uid,draw]
                else:
                    row = repeats[uid,draw]
                    key = row["stages"].get("PersistNative/PersistJudge")
                    path = old/"transport/visible"/key/"record.json" if key else None
                if path:
                    request = load(path.with_name("request.json"))
                    assert sha(request) == load(path)["request_sha256"]
                    _,answer,_ = split_response(request)
                    if draw > 1 and not letter:
                        assert sha(answer) == row["answer_sha256"]
            key = None
            if answer:
                template,a,b = native[uid]
                wire = dict(template,messages=[*template["messages"][:-1],dict(template["messages"][-1],content=a+answer+b)])
                key = sha([uid,draw,wire])
                wires[key] = wire
                coverage["identical_existing_wires"] += key in anchor["wires"]
            assignments.append([uid,draw,key])
    assert len(assignments)==82
    packet=dict(author=anchor["author"],parent=sha(anchor),assignments=assignments,wires=wires)
    raw=json.dumps(packet,ensure_ascii=False,sort_keys=True).encode()
    if destination.exists():
        assert destination.read_bytes()==raw
    else:
        destination.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with destination.open("xb") as f:
            os.fchmod(f.fileno(), 0o600)
            f.write(raw)
    return dict(roots=len(cards),allocated=len(assignments),available=len(wires),coverage=coverage,
                packet_sha256=sha(packet),fresh_scores=0)


if __name__=="__main__":
    print(json.dumps(build(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
