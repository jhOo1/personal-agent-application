"""Compare the original dynamic capability route to two shared-task-expert variants."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha

from shared_task_policy import ACTOR_ADDENDUM, PLANNER, task_plan


HERE = Path(__file__).resolve().parent
OLD_MODULE = HERE.parent / "adaptive_capability_composition_v1" / "capability_trial.py"
OLD = run_path(str(OLD_MODULE))
CROSS = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/study.py"))
ACTOR, ROUTER, ENGINE, PROBE, PACKET, WIRE = (OLD[k] for k in ("ACTOR", "ROUTER", "ENGINE", "PROBE", "packet", "wire"))
RUN = OLD["RUN"].with_name(HERE.name)
PRIVATE = RUN / "private"
SOURCE = OLD["PRIVATE"]
DATA = CROSS["data"]
READ = DATA.READ
MODEL = "qwen3.8-flash"
ARM_A, ARM_B1, ARM_B2 = "ADAPTIVE", "SHARED_TASK_ROUTE", "SHARED_MEMORY_ROUTE"
ROUTER_B2 = ROUTER.replace(
    "You see only the current task and known current facts.",
    "You see the current task, current facts, and original history. Read history only to decide whether "
    "each capability should be active for this task; do not select IDs, write a plan, or produce an answer."
).replace("Do not infer facts or guess particular memories.", "Do not infer facts or trust unsupported historic claims.")
LIMIT = {"SharedPlan": 26, "MemoryRoute": 26, "SharedActor": 52, "RPEvalJudge": 27,
         "BenchAttrs": 8 * 3 * 8, "PersistNative": 27}
CODE = ("trial.py", "shared_task_policy.py", "PROTOCOL.md", "run.sh")


def file_hashes():
    return {name: sha((HERE / name).read_bytes()) for name in CODE}


def prepare():
    original = READ(SOURCE / "FROZEN.json")
    old = READ(SOURCE / "RESULTS.json")
    the_a = {r["uid"]: r for r in old["rows"] if r["method"] == ARM_A}
    decisions = old["decisions"]
    items = []
    for card in original["rows"]:
        uid, task, history = (card[k] for k in ("uid", "task", "sources"))
        if (sha(WIRE(ROUTER, {"task": task}, 4096)) != card["route_hash"]
                or sha(WIRE(OLD["PROPOSER"], {"task": task, "history": history}, 4096)) != card["propose_hash"]):
            raise ValueError("Changing recovered Router or Proposer would break the comparison")
        a = the_a[uid]
        record = decisions[uid]
        baseline_packet = PACKET(task, history, record["proposals"], record["active"], a["effective_arm"])
        if sha(WIRE(ACTOR, baseline_packet, 8192)) != a["actor_request_sha256"]:
            raise ValueError("Archived A answer request failed exact reconstruction")
        if a["actor_status"] == "OK" and sha(a["answer"]) != a["answer_sha256"]:
            raise ValueError("Archived A answer changed")
        items.append({**card, "old_a": {k: a[k] for k in (
            "actor_status", "answer", "actor_request_sha256", "answer_sha256", "effective_arm",
            "visible_ids", "use_channels")},
            "decision": record, "plan_hash": sha(WIRE(PLANNER, {"task": task}, 4096)),
            "router_memory_hash": sha(WIRE(ROUTER_B2, {"task": task, "history": history}, 4096))})
    if len(items) != 26 or len({r["uid"] for r in items}) != 26:
        raise ValueError("Expected the original exposed 26-task allocation")
    return {"rows": items, "files": file_hashes(), "limits": LIMIT,
            "archive_service": original["service_reference_sha256"],
            "service": PROBE.read_reference()[1], "old_a": sha(original), "old_outputs": sha(old)}


def make_target(card, method, reply, request, lane_packet, mode):
    return {"uid": card["uid"], "benchmark": card["domain"], "group": card["group"], "stratum": card["stratum"],
            "method": method, "sources": card["sources"], "actor_status": reply["status"],
            "answer": reply.get("answer"), "answer_sha256": sha(reply["answer"]) if reply["status"] == "OK" else None,
            "actor_request_sha256": sha(request), "score": None, "effective_arm": mode,
            "visible_ids": [item["memory_id"] for item in lane_packet["history"]], "use_channels": lane_packet["uses"]}


def run(plan):
    module = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatcher = module["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    runner = dispatcher(plan)
    cards = {c["uid"]: c for c in plan["rows"]}
    first = {}
    for uid, card in cards.items():
        first[uid, "PLAN"] = WIRE(PLANNER, {"task": card["task"]}, 4096)
        first[uid, "ROUTE"] = WIRE(ROUTER_B2, {"task": card["task"], "history": card["sources"]}, 4096)
        if sha(first[uid, "PLAN"]) != card["plan_hash"] or sha(first[uid, "ROUTE"]) != card["router_memory_hash"]:
            raise ValueError("First-stage request changed after freezing")
    planned = runner.stage("SharedPlan", {key: req for key, req in first.items() if key[1] == "PLAN"}, score=True)
    routed = runner.stage("MemoryRoute", {key: req for key, req in first.items() if key[1] == "ROUTE"}, score=True)
    requests, packets, rows = {}, {}, []
    behavior = {}
    for uid, card in cards.items():
        task, history, previous = (card[k] for k in ("task", "sources", "decision"))
        a = card["old_a"]
        rows.append({"uid": uid, "benchmark": card["domain"], "group": card["group"], "stratum": card["stratum"],
                     "method": ARM_A, "sources": history, "score": None, **a})
        pr, rr = planned[uid, "PLAN"], routed[uid, "ROUTE"]
        plan_status, route_status = pr["status"], rr["status"]
        parsed, lanes = None, ()
        if plan_status == "OK":
            try:
                parsed = task_plan(pr["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                plan_status = "INVALID_TASK_PLAN"
        if route_status == "OK":
            try:
                lanes = OLD["route"](rr["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                route_status = "INVALID_ROUTE"
        behavior[uid] = {"plan_status": plan_status, "B1_route": previous["active"],
                         "B2_route": list(lanes), "B2_route_status": route_status}
        for arm, active, status in ((ARM_B1, previous["active"], previous["route_status"]),
                                    (ARM_B2, lanes, route_status)):
            mode = ("FULL_HISTORY" if previous["proposals"] is None else
                    "STATIC" if status != "OK" else ARM_A)
            packed = PACKET(task, history, previous["proposals"], active, mode)
            if parsed is not None:
                packed = {**packed, "task_expert": parsed}
                actor = ACTOR + ACTOR_ADDENDUM
            else:
                actor = ACTOR
            requests[uid, arm] = WIRE(actor, packed, 8192)
            packets[uid, arm] = packed, mode
    choices = runner.stage("SharedActor", requests, score=True)
    for (uid, arm), receipt in choices.items():
        rows.append(make_target(cards[uid], arm, receipt, requests[uid, arm], *packets[uid, arm]))

    def unified_scoring(stage, jobs, _cache=None):
        wires = {key: {**wire, "model": MODEL} for key, wire in jobs.items()}
        return runner.stage(stage, wires, score=True)

    # Source labels and author verdicts only enter these existing grading functions.
    OLD["grading"](rows, unified_scoring)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "behavior": behavior,
                                           "dispatch": runner.stats, "ledger": runner.ledger})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = PRIVATE / "FROZEN.json"
    with PROBE.runner_lock(RUN / "runner.lock"):
        if args.action == "freeze":
            plan = prepare()
            PROBE.freeze(pin, plan)
            print(json.dumps({"tasks": Counter(r["domain"] for r in plan["rows"]), "caps": LIMIT,
                              "same_service_as_A": plan["service"] == plan["archive_service"],
                              "freeze_sha256": sha(plan)}, sort_keys=True), flush=True)
            return
        plan = READ(pin)
        if plan["service"] != PROBE.read_reference()[1] or plan["files"] != file_hashes():
            raise ValueError("Shared expert freeze no longer reproduces current code or provider")
        if not (PRIVATE / "SETTLED.json").exists():
            run(plan)


if __name__ == "__main__":
    main()
