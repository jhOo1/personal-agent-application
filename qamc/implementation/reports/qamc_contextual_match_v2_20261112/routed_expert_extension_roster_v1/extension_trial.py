"""Deploy both routed contenders on the frozen exposed extension."""
import argparse
from collections import Counter
import json
from runpy import run_path

from generalist import generalist_packet, generalist_request, initial_state, updated_state
from inventory import CONTROL, HERE, READ, ROOT, sha
from prepare_inputs import ADAPTIVE, BASE, PRIVATE, PROBE, RUN, SHARED
from specialist_contracts import ALIAS, activated_requests, assemble


ARMS = ("GENERAL_ONE", "INDEPENDENT_K")
RPE_HELP = run_path(str(HERE.parent / "qwen_fixed_judge_crossover_v1/trial.py"))
TRANSFER = ADAPTIVE["grading"].__globals__["archive"].transfer
LIMITS = {"ExtensionGeneral": 26, "ExtensionSpecialist": 78, "ExtensionActor": 52,
          "DetailedJudge": 18, "Figure14Judge": 18, "BenchAttrs": 128, "PersistNative": 18}


def frozen_trial():
    shared = READ(PRIVATE / "INPUTS_FROZEN.json")
    ready = READ(PRIVATE / "READINESS.json")
    service = PROBE.read_reference()[1]
    wide = READ(ROOT / "qwen_fixed_judge_wide_v1/private/FROZEN.json")
    frames = READ(RPE_HELP["WIDE"] / "FROZEN.json")
    if shared["service"] != service or wide["service"] != service or wide["origin"] != sha(frames):
        raise ValueError("The prepared tasks and RPEval primary frames must use the same service and source")
    existing = {r["uid"]: r for r in READ(ROOT / "qwen_fixed_judge_wide_v1/private/SETTLED.json")["rows"]}
    codes = (HERE / "extension_trial.py", HERE / "EXTENSION_PROTOCOL.md",
             HERE.parent / "generalist_compute_control_v1/generalist.py",
             HERE.parent / "routed_specialist_contracts_v1/specialist_contracts.py")
    rows = []
    for c in shared["cards"]:
        uid = c["uid"]
        controls = ready["results"][uid]
        if any(controls[kind]["request_sha256"] != c["wires"][stage]
               for kind, stage in (("PLAN", "ExtensionPlan"), ("ROUTE", "ExtensionRoute"))):
            raise ValueError("Prepared task or route response did not match its original wire")
        if not c["sources"]:
            raise ValueError("Unexpected empty candidate universe")
        frozen = {**c, "plan": controls["PLAN"]["value"], "active": controls["ROUTE"]["value"],
                  "upstream_status": {k: v["status"] for k, v in controls.items()}}
        if c["domain"] == "RPEval":
            frozen["score_frames"] = frames["cards"][uid]["frames"]
            frozen["positions"] = existing[uid]["positions"]
        elif c["domain"] == "PersistBench" and c["scoring_reference"] != "COMMON_QWEN_FIRST_DRAW_8192":
            raise ValueError("PersistBench matched first-draw score frame changed")
        rows.append(frozen)
    if len(rows) != 26 or {r["uid"] for r in rows} != ready["results"].keys():
        raise ValueError("Expected every assigned task and shared request")
    schedules = {r["uid"]: {
        "GENERAL_ONE": ({"proposal": generalist_request(
            r["task"], r["sources"], initial_state(r["active"]), 1, len(r["active"]))}
            if r["active"] else {}),
        "INDEPENDENT_K": activated_requests(r["task"], r["sources"], r["active"])
    } for r in rows}
    return {"cards": rows, "service": service, "limits": LIMITS, "schedules": schedules,
            "shared_freeze": sha(shared), "shared_settled": sha(ready),
            "files": {file.name: sha(file.read_bytes()) for file in codes}}


def score_rpe(targets, cards, dispatch):
    for track in RPE_HELP["TRACKS"]:
        jobs = {}
        for row in targets:
            if row["benchmark"] != "RPEval" or row["actor_status"] != "OK":
                continue
            frame = cards[row["uid"]]["score_frames"][track]
            old = RPE_HELP["DATA"].judge_wire_for(frame, row["answer"])
            jobs[row["uid"], row["method"]] = {**old, "model": ALIAS}
        received = dispatch.stage(track, jobs, score=True)
        for row in targets:
            key = row["uid"], row["method"]
            if key in received:
                row.setdefault("scores", {})[track] = RPE_HELP["CROSS"]["score"](
                    received[key], cards[row["uid"]]["positions"], track)


def score_transfer(targets, domain, dispatch):
    cases, protocol, _ = TRANSFER.context(domain)
    cohort = [r for r in targets if r["benchmark"] == domain]
    cases = {r["uid"]: cases[r["uid"]] for r in cohort}
    stage = "BenchAttrs" if domain == "BenchPreS" else "PersistNative"
    protocol = {**protocol, "model": ALIAS}
    if domain == "PersistBench":
        protocol["stages"] = {key: {**value, "max_tokens": 8192} for key, value in protocol["stages"].items()}

    def wrapped(jobs):
        requested = {(uid, arm + "/" + field): request for (uid, arm, field), request in jobs.items()}
        replies = dispatch.stage(stage, requested, score=True)
        return {key: replies[key[0], key[1] + "/" + key[2]] for key in jobs}

    TRANSFER.grade(domain, cohort, cases, protocol, wrapped)


def run(plan):
    dispatch_type = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(plan)
    cards = {c["uid"]: c for c in plan["cards"]}
    calls = {}
    for arm, stage in zip(ARMS, ("ExtensionGeneral", "ExtensionSpecialist"), strict=True):
        jobs = {(uid, lane): request for uid, maps in plan["schedules"].items() for lane, request in maps[arm].items()}
        calls[arm] = dispatch.stage(stage, jobs, score=True)
    targets, wires, packets, traces = [], {}, {}, {}
    for uid, c in cards.items():
        task, history = c["task"], c["sources"]
        initial = initial_state(c["active"])
        first = calls["GENERAL_ONE"].get((uid, "proposal"))
        proposed, general_stats = updated_state(task, history, initial, first) if first else (initial, {})
        packets[uid, "GENERAL_ONE"], _ = generalist_packet(task, history, c["plan"], proposed)
        packets[uid, "INDEPENDENT_K"], individual_stats = assemble(
            task, history, c["plan"], c["active"],
            {lane: calls["INDEPENDENT_K"][uid, lane] for lane in c["active"]})
        traces[uid] = {"upstream": c["upstream_status"], "general": general_stats, "independent": individual_stats}
        for arm in ARMS:
            wires[uid, arm] = ADAPTIVE["wire"](BASE["ACTOR"], packets[uid, arm], 8192)
    PROBE.freeze(PRIVATE / "EXTENSION_TRACES.json", traces)
    for (uid, arm), answer in dispatch.stage("ExtensionActor", wires, score=True).items():
        targets.append(SHARED["make_target"](cards[uid], arm, answer, wires[uid, arm], packets[uid, arm], arm))
    score_rpe(targets, cards, dispatch)
    for domain in ("BenchPreS", "PersistBench"):
        score_transfer(targets, domain, dispatch)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": targets, "dispatch": dispatch.stats, "ledger": dispatch.ledger})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("check", "freeze", "run"))
    args = p.parse_args()
    plan = frozen_trial()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            path = PRIVATE / "EXTENSION_FROZEN.json"
            if args.action == "freeze":
                PROBE.freeze(path, plan)
            elif plan != READ(path):
                raise ValueError("Frozen paired extension changed")
            elif not (PRIVATE / "SETTLED.json").is_file():
                run(plan)
    print(json.dumps({"tasks": Counter(c["domain"] for c in plan["cards"]), "freeze_sha256": sha(plan),
                      "proposal_calls": {arm: sum(len(s[arm]) for s in plan["schedules"].values()) for arm in ARMS}},
                     sort_keys=True))


if __name__ == "__main__":
    main()
