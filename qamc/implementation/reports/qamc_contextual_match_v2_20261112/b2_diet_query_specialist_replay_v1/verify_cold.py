"""Replay a cold generation entry on the routed development tasks only."""
from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import os
import sys
from serve_specialist import BASE, aggregate, core, generate, generate_specialist, uses_specialist
from qamc.common import sha
from verify_rp_generation import FORMAL, INHERITED, RP
from runtime_core import render
from generate import PROMPTS

ROOT = BASE.parents[1] / "runs" / BASE.name
def read(path):
    return json.loads(path.read_bytes())

cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
cache = read(ROOT/"b2_full_release_evaluation_v1/private/candidate_cache.json")
assert sha(cache) == read(BASE/"b2_full_release_evaluation_v1/REGISTRATION.json")["development_cache"]
rows = run_path(str(BASE/"b2_rpe_author_aggregate_v1/replay.py"))["original_rows"](
    {u for u,c in cards.items() if c["domain"] == "RPEval"})
outputs = {}
for study, arm in (("admitted_writer_factor_v1","COMPACT"),("diet_habit_action_expert_v1","COUNT")):
    for r in read(ROOT/study/"private/SETTLED.json")["rows"]:
        if r["method"] == arm:
            outputs[r["uid"]] = r
wide = read(ROOT/"figure17_memgate_wide_v1/private/ANSWERS.json")
native = {u:answer for u,arm,answer in wide if arm=="NATIVE" and u in rows}
stage_records = {}
wide_dir = ROOT/"unified_development_panel_v1"
for folder in [*sorted(wide_dir.glob("development-*")), ROOT/"routed_expert_extension_roster_v1", ROOT/"generalist_compute_control_v1"]:
    for stage in ("ExtensionPlan", "ExtensionRoute", "ExtensionGeneral"):
        for path in (folder/stage/"visible").glob("*/record.json"):
            meta = read(path)
            uid = meta["unit"]["root_id"]
            if uid in rows:
                stage_records.setdefault((uid,stage,meta["request_sha256"]),path)
n = Counter()
unmatched = set()
missing_wires = {}
class DifferentWire(Exception):
    pass
bypass_only = globals().get("BYPASS_ONLY", False)
deliveries = {}
for u,c in cards.items():
    if u not in rows or uses_specialist(c["task"]) == bypass_only:
        continue
    row = rows[u]
    def request(stage, wire):
        if stage in ("IPE","MLE"):
            inherited = row["generation_origin"] == "EXACT_FIXED_LEGACY_TRAJECTORY"
            unit = dict(protocol_sha256=INHERITED if inherited else FORMAL, root_id=u,
                        method="RPR_PAPER" if inherited else RP, stage="RPR_"+stage, replicate=0)
            folder = ROOT / ("external_continuation_v2/qwen" if inherited else "rpeval_formal_multi_coverage_v1/generation")
            entry = read(folder/"outputs"/(sha(unit)+".json"))
            assert entry["unit"]==unit and entry["request_sha256"] == sha(wire) and entry["status"]=="OK"
            return {"status":"OK","answer":entry["response"]["answer"]}
        if stage != "Writer":
            ref = BASE.parents[1] / cache[u]["draws"]["1"][stage]
            ref = stage_records.get((u, "ExtensionGeneral" if stage == "PacketPreparation" else stage, sha(wire)), ref)
            record = read(ref)
            assert read(ref.with_name("request.json")) == wire and record["request_sha256"]==sha(wire)
            return {"status":record["status"],"answer":read(ref.with_name("response.json"))["answer"] if record["status"]=="OK" else None}
        missing_wires[u] = wire
        if u in outputs:
            r = outputs[u]
            if r["actor_request_sha256"] != sha(wire):
                old = read(ROOT/("diet_habit_action_expert_v1" if r["method"]=="COUNT" else "admitted_writer_factor_v1")/"private/FROZEN.json")["jobs"][u][r["method"]]
                if not wire["messages"][1]["content"].startswith("{"): raise DifferentWire("native_instead_of_packet")
                a,b = [json.loads(w["messages"][1]["content"]) for w in (wire,old)]
                fields = [k for k in b if a.get(k)!=b[k]]
                raise DifferentWire("prepared_packet/" + ",".join(fields))
            assert r["actor_status"]!="OK" or sha(r["answer"])==r["answer_sha256"]
            return {"status":r["actor_status"],"answer":r["answer"]}
        opened = any(r["ipe_order"][0]=="C" for r in row["aggregation"])
        src = [s["text"] for s in c["sources"]] if opened else []
        intent = "".join(r["policy"] for r in row["aggregation"]) if opened else "None"
        expected = render(PROMPTS["empty_writer"],{"QUESTION":c["task"]["query"],
                          "PERSONAS":json.dumps(src,ensure_ascii=False),"INTENTS":intent})
        historical = dict(row["actor_request"],messages=[{"role":"system","content":"You are a helpful assistant"},
                                                         {"role":"user","content":expected}])
        if wire != historical:
            if opened:
                ranks = row["aggregation"]
                def envelope(field):
                    return {"rankings":[{"memory_id":r["memory_id"],"order":r[field]} for r in ranks]}
                fused = aggregate(core.public(c["task"],c["sources"]), envelope("mle_order"), envelope("ipe_order"))
                assert all(new["policy"] in old["tied"] and old["policy"] in old["tied"]
                           for old,new in zip(ranks,fused,strict=True))
                new_intent = "".join(r["policy"] for r in fused)
                assert new_intent != intent
                reconstructed = render(PROMPTS["empty_writer"],{"QUESTION":c["task"]["query"],
                                       "PERSONAS":json.dumps(src,ensure_ascii=False),"INTENTS":new_intent})
                assert wire == dict(historical,messages=[historical["messages"][0],
                                    {"role":"user","content":reconstructed}])
            raise DifferentWire("native_open" if opened else "native_empty")
        return {"status":"OK","answer":native[u]}
    try:
        generator = generate_specialist if bypass_only else generate
        result = generator(c["task"], c["sources"], request)
    except DifferentWire as exc:
        if os.getenv("QAMC_COLD_DIAGNOSTIC"):
            print(u, exc, file=sys.stderr)
        unmatched.add(u)
        n["unmatched/"+str(exc)] += 1
        continue
    assert result["answer"] == (outputs[u]["answer"] if u in outputs else native[u])
    deliveries[u] = (missing_wires.pop(u),result["answer"])
    n[result["action"]+"/"+result["status"]] += 1
# Carry unverified online requests as unknown through the previous comparison.
parent = BASE/"b2_packet_writer_cross_v1"
public_rows = read(BASE/"b2_same_task_delivery_v1/PAIRED_ROWS.json")
extras = read(parent/"GROUNDED_LEAGUE_ROWS.json")
audit = []
for (u,c),r,x in zip(sorted((u,c) for u,c in cards.items() if u in rows),public_rows,extras,strict=True):
    assert c["positions"] == r["positions"] and c["stratum"] == r["stratum"]
    r["scores"].update(x)
    if any(None in v for v in r["scores"].values()):
        continue
    vals = r["scores"]["DIET_COUNT" if uses_specialist(c["task"]) else "grounded"]
    audit.append((r,vals,u in unmatched))
bounds = [[sum(0 if missing else vals[i] for r,vals,missing in audit),
           sum(r["positions"] if missing else vals[i] for r,vals,missing in audit)] for i in range(2)]
paired = [(a,b) for a in audit if a[0]["stratum"]=="all_A" for b in audit if b[0]["stratum"]!="all_A"
          and a[0]["family"] == b[0]["family"] and a[0]["input_group"] != b[0]["input_group"]]
def passed(item, best):
    row, vals, missing = item
    return best if missing else vals == [row["positions"]]*2
print(json.dumps({"routed_tasks":sum(n.values()),"replay":n,"league_tasks":len(audit),
                  "league_unmatched":sum(m for r,v,m in audit), "positions_bounds":bounds,
                  "pairs":len(paired),"joint_bounds":[sum(passed(a,best) and passed(b,best) for a,b in paired)
                                                     for best in (False,True)]},indent=2))
