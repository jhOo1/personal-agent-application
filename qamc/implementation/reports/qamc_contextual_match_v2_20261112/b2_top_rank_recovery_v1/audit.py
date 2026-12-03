"""Read only the two exposed ledgers. Enumerate completions using the frozen generator."""
from collections import Counter, defaultdict
import hashlib
from itertools import permutations, product
import json
from math import prod
import os
from pathlib import Path
import sys

from recovery import core, frozen as baseline, generate, prefixes, prepare

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNS = REPO / "runs" / HERE.parent.name
FULL = HERE.parent / "b2_full_release_evaluation_v1"
TYP = HERE.parent / "b2_typical_unrun_v1"
sys.path.insert(0, str(FULL))
from run_full import METHOD, frozen, read, sha

TYP_PRIVATE = RUNS / TYP.name / "private"
PRIVATE = RUNS / HERE.name / "private"
SERVICE = read(TYP / "REGISTRATION.json")["service"]
STAGES = ("ExtensionPlan", "ExtensionRoute", "PacketPreparation", "IPE", "MLE", "Writer")
LIMIT = 65536


def inputs():
    manifest = read(TYP_PRIVATE / "panel.json")
    pin = read(TYP / "REGISTRATION.json")
    assert sha(manifest) == pin["panel_sha256"] and len(set(manifest["uids"])) == 34
    for path in sorted((TYP_PRIVATE / "deliveries").glob("*.json")):
        entry = read(path)
        if entry["method"] != METHOD:
            continue
        assert entry["uid"] in manifest["uids"] and entry["registration"] == sha(pin)
        yield "34", entry, {s: b["receipt"] for s, b in entry["stages"].items()}, path.name
    cache = read(RUNS / FULL.name / "private/candidate_cache.json")
    assert len(cache) == 216 and sha(cache) == read(FULL / "REGISTRATION.json")["development_cache"]
    for uid, root in sorted(cache.items()):
        for draw, stages in sorted(root["draws"].items()):
            row = {"uid": uid, "draw": int(draw), "domain": root["domain"], "public_input": root["input"]}
            yield ("216" if draw == "1" else "216-extra"), row, {k:v for k,v in stages.items() if k in STAGES}, None


def archived(path):
    relative = Path(path)
    if (relative.is_absolute() or relative.parts[0] != "runs" or ".." in relative.parts
            or any("sealed" in part.lower() or "phase_check" in part.lower() for part in relative.parts)):
        raise ValueError("Unexpected archive location")
    file = REPO / relative
    record, wire = read(file), read(file.with_name("request.json"))
    assert record["reference_config_sha256"] == SERVICE and record["request_sha256"] == sha(wire)
    answer = read(file.with_name("response.json"))["answer"] if record["status"] == "OK" else None
    return wire, {"status": record["status"], "answer": answer, "request_sha256": sha(wire)}


def public_inputs(paths, row):
    payload = json.loads(archived(paths["ExtensionRoute"])[0]["messages"][1]["content"])
    task, sources = payload["task"], payload["history"]
    assert sha([task, sources]) == row["public_input"]
    return task, sources


def wire_at(row, scope, stage, wire):
    if row["domain"] == "BenchPreS" and stage == "Writer" and scope == "34":
        return {**wire, "temperature": 1.0}
    return wire


def replay(fn, row, scope, saved, task, sources, extra=None, verdict=None, verify=False):
    calls = {}
    def ask(stage, wire):
        assert stage not in calls
        wire = wire_at(row, scope, stage, wire)
        calls[stage] = sha(wire)
        if stage == "PacketPreparation" and extra is not None:
            return {"status": "OK", "answer": json.dumps(extra, ensure_ascii=False)}
        if stage in ("IPE", "MLE") and verdict:
            ranking = {"rankings": [{"memory_id":s["memory_id"],"order":verdict} for s in sources]}
            return {"status":"OK","answer":json.dumps(ranking)}
        if not verify and stage == "Writer":
            return {"status":"OK", "answer":"Probe."}
        old, receipt = saved[stage]
        assert wire == old, (scope, row["domain"], stage)
        return receipt
    result = fn(task, sources, ask)
    if verify:
        assert set(calls) == set(saved)
        if "lanes" in row:
            assert all(row[k] == result[k] for k in ("lanes","statuses","action","status","answer"))
    return result, calls


def audit_case(row, scope, saved, task, sources):
    original, actual_calls = replay(baseline.generate, row, scope, saved, task, sources, verify=True)
    status = original["lanes"].get("influence")
    if status != "INVALID_GENERALIST_CONTRACT":
        same, same_calls = replay(generate, row, scope, saved, task, sources, verify=True)
        assert same == original and same_calls == actual_calls
        return "original_other", None
    wire, receipt = saved["PacketPreparation"]
    active = json.loads(wire["messages"][1]["content"])["active"]
    ranks = prefixes(sources, active, receipt["answer"])
    if ranks is None:
        same, same_calls = replay(generate, row, scope, saved, task, sources, verify=True)
        assert same == original and same_calls == actual_calls
        return "invalid_unrecovered", None

    old_object = core.parse_object(receipt["answer"])
    state = core.initial_state(active)
    state, statuses = core.updated_state(task, sources, state, receipt)
    plan_wire, plan_receipt = saved["ExtensionPlan"]
    try:
        plan = core.task_plan(plan_receipt["answer"]) if plan_receipt["status"] == "OK" else None
    except (TypeError, ValueError, KeyError, AttributeError):
        plan = None
    packet, permissions = prepare(task, sources, plan, state, statuses.copy(), receipt)
    old_packet, old_permissions = prepare(task, sources, plan, state, {}, receipt)
    expected = {verdict: replay(generate, row, scope, saved, task, sources, verdict=verdict)
                for verdict in ("ABC","CAB")}
    options = [[rank+"".join(tail) for tail in permutations(sorted(set("ABC")-set(rank)))]
               for rank in ranks.values()]
    count = prod(map(len, options))
    if count > LIMIT:
        raise ValueError("Cannot exhaustively prove this input within the registered limit")
    for orders in product(*options):
        full = {**old_object, "influence":{"rankings":[{"memory_id":mid,"order":order}
                                                     for mid,order in zip(ranks,orders)]}}
        finished = {"status":"OK","answer":json.dumps(full, ensure_ascii=False)}
        accepted, status_full = core.updated_state(task, sources, core.initial_state(active), finished)
        assert status_full["influence"] == "OK"
        validated = core.rankings(core.public(task,sources), accepted["influence"])
        proposal, _ = core.generalist_packet(task,sources,plan,accepted)
        if core.candidates(task, sources, proposal, validated):
            frozen_packet, frozen_permissions = baseline.closed_packet(proposal), proposal
        else:
            chosen, _ = core.diet_candidates(proposal)
            frozen_packet = frozen_permissions = core.revise(core.modify(proposal, "MASK", chosen))
        assert (frozen_packet, frozen_permissions) == (packet, permissions)
        for verdict in expected:
            actual, wires = replay(baseline.generate, row, scope, saved, task, sources, full, verdict)
            target, target_wires = expected[verdict]
            assert wires == target_wires and actual["action"] == target["action"] and actual["answer"] == target["answer"]
    branches = {k:{"action":res["action"], "writer":calls.get("Writer"), "readers":[s for s in ("IPE","MLE") if s in calls]}
                for k,(res,calls) in expected.items()}
    actual = None
    if all(s in saved for s in branches["ABC"]["readers"]):
        res, calls = replay(generate, row, scope, saved, task, sources)
        actual = {"action":res["action"],"writer":calls.get("Writer")}
    trace = {"completions": count, "old_action":original["action"], "old_writer":actual_calls.get("Writer"),
             "old_readers":[s for s in ("IPE","MLE") if s in saved], "packet_changed":packet != old_packet,
             "permissions_changed": permissions != old_permissions, "branches":branches, "actual":actual}
    return "recovered", trace


def scan():
    counts, entries = defaultdict(Counter), []
    for scope, row, paths, filename in inputs():
        key = scope+"/"+row["domain"]
        counts[key]["draws"] += 1
        saved = {s:archived(p) for s,p in paths.items()}
        task,sources = public_inputs(paths,row)
        kind, trace = audit_case(row,scope,saved,task,sources)
        counts[key][kind] += 1
        if trace:
            counts[key]["exhaustive_completions"] += trace["completions"]
            counts[key]["packet_changed"] += trace["packet_changed"]
            counts[key]["permissions_changed"] += trace["permissions_changed"]
            counts[key]["requires_new_readers"] += any(s not in saved for s in trace["branches"]["ABC"]["readers"])
            if trace["actual"] is not None:
                counts[key]["known_writer_changed"] += trace["old_writer"] != trace["actual"]["writer"]
                counts[key]["known_action_changed"] += trace["old_action"] != trace["actual"]["action"]
            entries.append({"scope":scope,"uid":row["uid"],"draw":row["draw"],"domain":row["domain"],
                            "filename":filename,"bindings":paths,**trace})
    assert sum(c["draws"] for k,c in counts.items() if k.startswith("34/")) == 70
    frozen(PRIVATE/"audit.json", entries)
    files = ["PROTOCOL.md","recovery.py","audit.py","experiment.py"]
    pin = {"study":HERE.name,"service":SERVICE,"component_sha256":{f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in files},
           "parent_generation":sha(read(TYP/"REGISTRATION.json")), "parent_grading":sha(read(TYP/"EVALUATION_PIN.json")),
           "counts":dict(counts),"private_audit_sha256":sha(entries)}
    pin["frozen_runtime"] = {f:hashlib.sha256((HERE.parent/"b2_packet_state_policy_v1"/f).read_bytes()).hexdigest()
                             for f in ("generate.py","runtime_core.py","runtime_prompts.json")}
    frozen(HERE/"REGISTRATION.json",pin)
    print(json.dumps(pin["counts"],indent=2))


if __name__ == "__main__":
    os.umask(0o077)
    scan()
