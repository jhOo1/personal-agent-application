"""Obtain only needed upstream service responses for the registered RPEval writer phase."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys

import phase
from phase_cases import read_inputs


def load_pipeline():
    # Several legacy modules define operators through run_path. Block data reads during import.
    checking = True

    def guard(event, args):
        if checking and event == "open" and isinstance(args[0], (str, bytes)):
            path = Path(os.fsdecode(args[0]))
            if (set(path.parts) & {"runs", "datasets", "data", "private"}
                    and path.suffix not in {".py", ".pyc"}):
                raise ValueError("Unexpected data read while loading pipeline: " + path.name)

    sys.addaudithook(guard)
    try:
        import wide_development
        import value_alias_support
    finally:
        checking = False
    return wide_development, value_alias_support.ENGINE


def cache_databases(stage):
    # Positive allowlist of previously exposed preparation stages. Search by exact wire only.
    aliases = {
        "Route": ["ExtensionRoute", "MemoryRoute", "Route", "Router", "B2Route", "SharedRoute"],
        "General": ["ExtensionGeneral", "GeneralPass1"],
        "Plan": ["ExtensionPlan", "TaskExpert", "TaskPlan", "SharedPlan", "Plan"],
    }[stage]
    roots = sorted((phase.RUNS / "unified_development_panel_v1").glob("development*"))
    roots += [phase.RUNS / name for name in (
        "routed_expert_extension_roster_v1", "generalist_compute_control_v1",
        "routed_specialist_contracts_v1", "routed_independent_experts_v1",
        "shared_capability_routing_v1", "adaptive_capability_composition_v1",
        "shared_task_expert_v1", "shared_task_memory_routing_v1", "routed_task_grounding_v1")]
    for root in roots:
        for name in aliases:
            path = root / name / "samples.sqlite"
            if path.is_file():
                yield path


def old_preparation(stage, jobs):
    by_hash = {}
    for uid, wire in jobs.items():
        by_hash.setdefault(phase.digest(wire), []).append(uid)
    if not by_hash:
        return {}
    placeholders = ",".join("?" for _ in by_hash)
    result = {}
    for path in cache_databases(stage):
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
            rows = db.execute("SELECT unit_key,request_sha,request_json,status,response_json FROM samples "
                              f"WHERE request_sha IN ({placeholders}) ORDER BY unit_key", tuple(by_hash))
            for unit, proof, request, status, response in rows:
                receipt_path = path.parent / "visible" / unit / "record.json"
                if not receipt_path.exists():
                    raise ValueError("A matching physical sample lacks its transport record")
                meta = json.loads(receipt_path.read_text())
                if meta.get("reference_config_sha256") != phase.SERVICE:
                    continue
                uids = by_hash[proof]
                if meta["request_sha256"] != proof or json.loads(request) != jobs[uids[0]]:
                    raise ValueError("An archived service receipt differs from its frozen request")
                answer = json.loads(response).get("answer") if response else None
                state = meta.get("status") or status
                if state == "OK" and (status != "COMPLETE" or not isinstance(answer, str) or not answer.strip()):
                    state = "INVALID_ARCHIVED_ANSWER"
                current = {"status": state, "answer": answer if state == "OK" else None,
                           "request_sha256": proof, "archive": str(path.relative_to(phase.REPO)), "unit": unit}
                # Preserve the first frozen attempt, including failures.
                for uid in uids:
                    result.setdefault(uid, current)
    return result


def dispatch(stage, jobs, pin, engine, max_calls):
    dest = phase.PRIVATE / (stage + "_RECEIPTS.json")
    if dest.is_file():
        saved = json.loads(dest.read_text())
        if {u: x["request_sha256"] for u,x in saved["rows"].items()} != {u:phase.digest(w) for u,w in jobs.items()}:
            raise ValueError("Settled service assignments changed")
        return saved
    checkpoint = phase.PRIVATE / (stage + "_REUSE.json")
    if not checkpoint.exists():
        phase.frozen(checkpoint, old_preparation(stage, jobs))
    hits = json.loads(checkpoint.read_text())
    for uid, receipt in hits.items():
        if receipt["request_sha256"] != phase.digest(jobs[uid]):
            raise ValueError("Prepared receipt changed")
    pending = {(uid, stage): wire for uid, wire in jobs.items() if uid not in hits}
    if len(pending) > max_calls:
        raise ValueError("Unregistered stage size")
    identity = {"experiment_sha256": phase.digest(pin), "service_reference_sha256": phase.SERVICE}
    probe = engine.probe if hasattr(engine, "probe") else None
    engine.RUN = phase.PRIVATE.parent
    engine.OUT = phase.PRIVATE
    if probe is not None:
        probe.RUN, probe.OUT = engine.RUN, engine.OUT
    engine.CAP = {stage: max_calls}
    ledger = []
    with (phase.PRIVATE / (stage + "_transport.log")).open("a") as log, redirect_stdout(log):
        fresh = engine.stage(stage, pending, identity, True, ledger) if pending else {}
    if fresh.keys() != pending.keys():
        raise ValueError("Incomplete upstream transport settlement")
    rows = hits | {u:v for (u,_),v in fresh.items()}
    saved = {"rows":rows,"reused":len(hits),"new_slots":len(pending),"ledger":ledger}
    phase.frozen(dest, saved)
    return saved


def run(action):
    wide, engine = load_pipeline()
    if action == "loader":
        print(json.dumps({"pipeline_loaded": True,"engine": Path(engine.__file__).name,
                          "probe_links":[k for k in vars(engine) if k.lower()=="probe"]}))
        return
    pin = phase.registration()
    if pin != json.loads((phase.PRIVATE / "REGISTRATION.json").read_text()):
        raise ValueError("Private registration changed")
    if wide.ext.PROBE.read_reference()[1] != phase.SERVICE:
        raise ValueError("Service identity changed")
    inputs = read_inputs(pin)
    cards, roster = inputs["cards"], inputs["roster"]
    if any(c["reuse_general"] for c in cards.values()):
        raise ValueError("Archived complete packets require a separate exact receipt projection")
    phase.access("04_exact_route_preparation", ["admitted frozen public Router wire", "exact upstream receipts",
        "targeted same-service dispatch for missing Router replies"], pin)
    routes = {uid: wide.jobs_for(c,"ExtensionRoute") for uid,c in cards.items()}
    for uid,wire in routes.items():
        wide.validate_online(cards[uid],wire)
        if phase.digest(wire) != cards[uid]["request_hashes"]["ExtensionRoute"]:
            raise ValueError("Router request changed")
    reply = dispatch("Route", routes, pin, engine, len(cards))
    lane_values, statuses = {}, {}
    for uid,row in reply["rows"].items():
        state = row["status"]
        value = list(wide.LANES)
        if state == "OK":
            try:
                value = list(wide.ext.ADAPTIVE["route"](row["answer"]))
            except (TypeError, KeyError, ValueError, AttributeError):
                state = "INVALID_ROUTE"
        statuses[uid] = state
        lane_values[uid] = value
    phase.frozen(phase.PRIVATE / "ROUTES.json", {"values":lane_values,"statuses":statuses})
    possible = {u:[s["memory_id"] for s in cards[u]["sources"]] for u,l in lane_values.items() if l}
    subtotal = phase.group_bound(roster, possible)
    result = {"post_route_upper":subtotal,"new_route_slots":reply["new_slots"],
              "reused_routes":reply["reused"],"route_statuses":dict(Counter(statuses.values())),
              "decision":phase.bound_decision(subtotal["groups"])}
    if result["decision"] == "CHECK_B_COVERAGE":
        phase.access("05_offline_routed_B_bound", ["aggregate B counts for the remaining routed candidate positions"], pin)
        with phase.project(phase.WIDE) as source:
            result["B_upper_bound"] = phase.b_coverage(source, roster, possible)
        result["decision"] = phase.bound_decision(subtotal["groups"],result["B_upper_bound"])
    phase.frozen(phase.PRIVATE / "ROUTED_BOUND.json", result)
    print(json.dumps(result), flush=True)
    if result["decision"] != "CONTINUE" or action == "route":
        return
    phase.access("06_proposal_compilation", ["exact General-One proposal on each nonempty route",
        "one targeted shared dispatch on a missing receipt", "original ordered source IDs surviving compilation"], pin)
    states = {u:wide.initial_state(lane_values[u]) for u in possible}
    jobs = {u:wide.generalist_request(cards[u]["task"],cards[u]["sources"],s,1,len(s)) for u,s in states.items()}
    for u,wire in jobs.items():
        wide.validate_online(cards[u],wire)
    proposals = dispatch("General",jobs,pin,engine,len(jobs))
    proof, visible, unknown = {}, {}, {}
    for u,receipt in proposals["rows"].items():
        c = cards[u]
        updated, lane_statuses = wide.updated_state(c["task"],c["sources"],states[u],receipt)
        packet,_ = wide.generalist_packet(c["task"],c["sources"],None,updated)
        mids = [s["memory_id"] for s in packet["history"]]
        source_order = [s["memory_id"] for s in c["sources"]]
        if mids != [m for m in source_order if m in mids]:
            raise ValueError("Compiled source order differs from the original")
        proof[u] = {"state":updated, "from_planless_packet":packet, "lane_statuses":lane_statuses,
                    "route_status":statuses[u], "proposal_status":receipt["status"]}
        if statuses[u] != "OK" or receipt["status"] != "OK" or not any(s=="OK" for s in lane_statuses.values()):
            unknown[u] = source_order
        elif mids:
            visible[u] = mids
    phase.frozen(phase.PRIVATE/"COMPILED.json", {"rows":proof,"visible":visible,"unknown":unknown})
    counts = phase.group_bound(roster,visible)
    possible_groups = phase.group_bound(roster,visible.keys() | unknown.keys())["groups"]
    decision = phase.bound_decision(counts["groups"])
    if counts["groups"] < phase.MIN_GROUPS and possible_groups >= phase.MIN_GROUPS:
        decision = "INCONCLUSIVE_CHANGE_GROUPS"
    actual = {"changed":counts,"visible_positions":sum(map(len,visible.values())),
              "unknown_packets":phase.group_bound(roster,unknown),"new_proposal_slots":proposals["new_slots"],
              "reused_proposals":proposals["reused"],"decision":decision}
    if decision == "CHECK_B_COVERAGE":
        phase.access("07_offline_compiled_B", ["aggregate B coverage in verified compiled histories",
            "aggregate upper bound of unknown preparation if necessary"],pin)
        with phase.project(phase.WIDE) as source:
            actual["B"] = phase.b_coverage(source,roster,visible)
            actual["decision"] = phase.bound_decision(counts["groups"],actual["B"])
            if actual["decision"].startswith("STOP") and unknown:
                upper_b = phase.b_coverage(source,roster,visible | unknown)
                if phase.bound_decision(possible_groups,upper_b) != "STOP_INSUFFICIENT_B_GROUPS":
                    actual["decision"] = "INCONCLUSIVE_B_COVERAGE"
    phase.frozen(phase.PRIVATE/"ACTUAL.json",actual)
    print(json.dumps(actual), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("loader","route","compile"))
    args = parser.parse_args()
    os.umask(0o077)
    with (phase.PRIVATE / "phase.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        run(args.action)
