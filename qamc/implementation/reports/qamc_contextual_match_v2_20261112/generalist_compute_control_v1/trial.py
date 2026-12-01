"""Budget-matched revisable generalist versus archived independent B2."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

from generalist import generalist_packet, generalist_request, initial_state, updated_state
from qamc.common import sha
from specialist_contracts import ALIAS


HERE = Path(__file__).resolve().parent
BASE = run_path(str(HERE.parent / "routed_specialist_contracts_v1/trial.py"))
PREVIOUS, PROBE, READ, PARENT = (BASE[k] for k in ("PREVIOUS", "PROBE", "READ", "PARENT"))
RUN = BASE["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
INDEPENDENT = "INDEPENDENT_MEMORY_ROUTE"
ARMS = ("GENERAL_ONE", "GENERAL_MATCHED")
LIMITS = {"GeneralPass1": 26, "GeneralPass2": 26, "GeneralPass3": 26,
          "GeneralActor": 52, "RPEvalJudge": 18, "BenchAttrs": 128, "PersistNative": 18}


def identity():
    pinned = (HERE / "generalist.py", HERE / "trial.py", HERE / "PROTOCOL.md", HERE / "run.sh",
              HERE.parent / "routed_specialist_contracts_v1/trial.py",
              HERE.parent / "routed_specialist_contracts_v1/specialist_contracts.py")
    return {p.relative_to(HERE.parent).as_posix(): sha(p.read_bytes()) for p in pinned}


def prepare():
    original = BASE["PRIVATE"]
    parent, settled = (READ(original / f"{k}.json") for k in ("FROZEN", "SETTLED"))
    if parent["service"] != PROBE.read_reference()[1] or len(parent["cards"]) != 26:
        raise ValueError("Unexpected service or inherited allocation")
    source_traces = READ(original / "TRACES.json")
    scores = {(r["uid"], r["method"]): r for r in settled["rows"]}
    cards = []
    for c in parent["cards"]:
        uid, task, history, plan = (c[k] for k in ("uid", "task", "sources", "plan"))
        active = c["route"][INDEPENDENT] if history else []
        trace = source_traces[f"{uid}|{INDEPENDENT}"]
        result = scores[uid, INDEPENDENT]
        if (set(active) != trace["lanes"].keys() or not set(active) <= parent["schedule"][uid].keys()
                or trace["request_sha256"] != result["actor_request_sha256"]
                or result["actor_status"] != "OK" or result["answer_sha256"] != sha(result["answer"])):
            raise ValueError("Inherited execution no longer matches the frozen independent route")
        first = generalist_request(task, history, initial_state(active), 1, len(active)) if active else None
        if first is not None and uid in json.dumps(first, ensure_ascii=False):
            raise ValueError("Case identity appeared inside the public request")
        cards.append({**c, "active": active, "pass_one_request_sha256": sha(first)})
    return {"cards": cards, "service": parent["service"], "limits": LIMITS,
            "independent_freeze_sha256": sha(parent), "independent_settled_sha256": sha(settled),
            "protocol_files": identity()}


def grade_qwen(targets, dispatch):
    grading = PARENT["grading"]
    transfer = grading.__globals__["archive"].transfer
    original_context, original_match = transfer.context, transfer.matching_grading_receipts

    def context(benchmark):
        cases, protocol, controls = original_context(benchmark)
        return cases, {**protocol, "model": ALIAS}, controls

    def matching(benchmark, *args):
        # Match the current PersistBench Qwen payload through Dispatch's exact
        # same-service receipt census rather than the legacy GPT archive.
        return ({}, []) if benchmark == "PersistBench" else original_match(benchmark, *args)

    def stage(name, requests, _unused_cache=None):
        return dispatch.stage(name, {k: {**w, "model": ALIAS} for k, w in requests.items()}, score=True)

    with patch.object(transfer, "context", context), patch.object(transfer, "matching_grading_receipts", matching):
        grading(targets, stage)


def run(plan):
    module = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatcher = module["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatcher(plan)
    cards = {c["uid"]: c for c in plan["cards"]}
    decisions = {uid: initial_state(c["active"]) for uid, c in cards.items()}
    one = {}
    traces = {}
    for step in (1, 2, 3):
        stage = f"GeneralPass{step}"
        jobs = {}
        for uid, c in cards.items():
            count = len(c["active"])
            if step <= count:
                request = generalist_request(c["task"], c["sources"], decisions[uid], step, count)
                if step == 1 and sha(request) != c["pass_one_request_sha256"]:
                    raise ValueError("First generalist request changed after freezing")
                jobs[uid, stage] = request
        for (uid, _), receipt in dispatch.stage(stage, jobs, score=True).items():
            c = cards[uid]
            decisions[uid], statuses = updated_state(c["task"], c["sources"], decisions[uid], receipt)
            traces[uid, stage] = {"request_sha256": sha(jobs[uid, stage]), "statuses": statuses}
        if step == 1:
            one = decisions.copy()
    requests, packets = {}, {}
    for uid, c in cards.items():
        for arm, stores in zip(ARMS, (one, decisions), strict=True):
            packet, statuses = generalist_packet(c["task"], c["sources"], c["plan"], stores[uid])
            packets[uid, arm] = packet
            requests[uid, arm] = PARENT["wire"](BASE["ACTOR"], packet, 8192)
            traces[uid, arm] = {"request_sha256": sha(requests[uid, arm]), "statuses": statuses,
                                "source_ids": [r["memory_id"] for r in packet["history"]]}
    PROBE.freeze(PRIVATE / "TRACES.json", [[*key, value] for key, value in traces.items()])
    answers = dispatch.stage("GeneralActor", requests, score=True)
    targets = [PREVIOUS["make_target"](cards[uid], arm, response, requests[uid, arm], packets[uid, arm], arm)
               for (uid, arm), response in answers.items()]
    grade_qwen(targets, dispatch)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": targets, "dispatch": dispatch.stats,
                                           "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    if args.action == "check":
        plan = prepare()
    else:
        PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with PROBE.runner_lock(RUN / "runner.lock"):
            pin = PRIVATE / "FROZEN.json"
            if args.action == "freeze":
                plan = prepare()
                PROBE.freeze(pin, plan)
            else:
                plan = READ(pin)
                if plan != prepare():
                    raise ValueError("Frozen control allocation changed")
                if not (PRIVATE / "SETTLED.json").exists():
                    run(plan)
    print(json.dumps({"tasks": Counter(c["domain"] for c in plan["cards"]),
                      "pass_counts": Counter(len(c["active"]) for c in plan["cards"]),
                      "proposal_calls": sum(len(c["active"]) for c in plan["cards"]),
                      "frozen_sha256": sha(plan)}, sort_keys=True))


if __name__ == "__main__":
    main()
