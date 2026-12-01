"""Compare independent routed expert returns against the fixed joint-Proposer controls."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from proposals.qamc_protocol_alignment.sampling import sampling_key
from qamc.common import sha

from shared_task_policy import ACTOR_ADDENDUM, task_plan
from specialist_contracts import ALIAS, LANES, activated_requests, assemble


HERE = Path(__file__).resolve().parent
PREVIOUS = run_path(str(HERE.parent / "shared_task_expert_v1" / "trial.py"))
PARENT, PROBE, READ = (PREVIOUS[k] for k in ("OLD", "PROBE", "READ"))
SOURCE = PREVIOUS["RUN"]
RUN = SOURCE.with_name(HERE.name)
PRIVATE = RUN / "private"
OUTER = ("INDEPENDENT_TASK_ROUTE", "INDEPENDENT_MEMORY_ROUTE")
FILES = ("trial.py", "specialist_contracts.py", "run.sh", "TRIAL_PROTOCOL.md")
ACTOR = PARENT["ACTOR"] + ACTOR_ADDENDUM + """
The uses object contains contributions from independently routed specialists. For influence, only the
positions map is source evidence. C estimates a required choice, and B estimates useful optional support.
Grounding lists original IDs that identify relevant task facts or constraints. Expression maps original
IDs to fallible, bounded expression guidance. Validate each contribution in the original context.
Grounding never converts a private opinion into public evidence. Keep the full requested deliverable."""
CAP = {"RoutedSpecialist": 78, "RoutedActor": 52, "RPEvalJudge": 18,
       "BenchAttrs": 8 * 2 * 8, "PersistNative": 18}


def files():
    return {n: sha((HERE / n).read_bytes()) for n in FILES}


def originals(pin, stage, kind):
    shots = {uid: receipt for uid, arm, receipt in READ(SOURCE / "private" / f"{stage}_ARCHIVE.json")
             if arm == kind}
    jobs = READ(SOURCE / "private" / f"{stage}_MANIFEST.json")["units"]
    label = "plan_hash" if kind == "PLAN" else "router_memory_hash"
    cards = {r["uid"]: r for r in pin["rows"]}
    for job in jobs:
        unit = job["unit"]
        uid = unit["root_id"]
        if unit["method"] != kind or sha(job["request"]) != cards[uid][label]:
            raise ValueError("Unexpected or changed inherited request")
        parent = SOURCE / stage / "visible" / sampling_key(unit)
        record = READ(parent / "record.json")
        if (record["reference_config_sha256"] != pin["service"] or sha(job["request"]) != record["request_sha256"]
                or uid in shots or record["status"] == "PENDING_DELIVERY_UNKNOWN"):
            raise ValueError("Inherited route or shared-plan receipt is unstable")
        shots[uid] = {"status": record["status"], "request_sha256": record["request_sha256"],
                      "answer": READ(parent / "response.json")["answer"] if record["status"] == "OK" else None}
    if shots.keys() != cards.keys() or any(r["request_sha256"] != cards[uid][label] for uid, r in shots.items()):
        raise ValueError("Expected 26 exact inherited requests")
    return shots


def prepare():
    pin = READ(SOURCE / "private/FROZEN.json")
    if pin["service"] != PROBE.read_reference()[1]:
        raise ValueError("Provider changed after the first architecture comparison")
    plans, routes = originals(pin, "SharedPlan", "PLAN"), originals(pin, "MemoryRoute", "ROUTE")
    cards, schedule = [], {}
    for r in pin["rows"]:
        uid, task, history = r["uid"], r["task"], r["sources"]
        plan, p_status = None, plans[uid]["status"]
        if p_status == "OK":
            try:
                plan = task_plan(plans[uid]["answer"])
            except (TypeError, KeyError, ValueError, AttributeError):
                p_status = "INVALID_TASK_PLAN"
        try:
            memory_route = PARENT["route"](routes[uid]["answer"]) if routes[uid]["status"] == "OK" else LANES
        except (TypeError, KeyError, ValueError, AttributeError):
            memory_route = LANES
        task_route = r["decision"]["active"] if r["decision"]["route_status"] == "OK" else LANES
        selected = dict(zip(OUTER, (task_route, memory_route), strict=True))
        jobs = activated_requests(task, history, tuple(sorted(set(task_route) | set(memory_route))))
        if any(any(k in req for k in ("benchmark", "gold", "uid")) or uid in json.dumps(req, ensure_ascii=False)
               for req in jobs.values()):
            raise ValueError("Private keys or task ID crossed the model boundary")
        schedule[uid] = jobs
        cards.append(dict(uid=uid, task=task, sources=history, domain=r["domain"], group=r["group"],
                          stratum=r["stratum"], route=selected, plan=plan, plan_status=p_status))
    return {"service": pin["service"], "cards": cards, "schedule": schedule,
            "parent_sha256": sha(pin), "files": files(), "limits": CAP}


def run(pin):
    module = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatcher = module["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    runner = dispatcher(pin)
    received = runner.stage("RoutedSpecialist", {
        (uid, lane): request for uid, records in pin["schedule"].items() for lane, request in records.items()
    }, score=True)
    requests, traces, packets = {}, {}, {}
    cards = {c["uid"]: c for c in pin["cards"]}
    for uid, row in cards.items():
        for arm in OUTER:
            active = tuple(row["route"][arm]) if row["sources"] else ()
            packet, statuses = assemble(row["task"], row["sources"], row["plan"], active,
                                        {lane: received[uid, lane] for lane in active})
            requests[uid, arm] = PARENT["wire"](ACTOR, packet, 8192)
            packets[uid, arm] = packet
            traces[f"{uid}|{arm}"] = dict(lanes=statuses, visible_ids=[x["memory_id"] for x in packet["history"]],
                                           uses=packet["uses"], request_sha256=sha(requests[uid, arm]))
    PROBE.freeze(PRIVATE / "TRACES.json", traces)
    answers = runner.stage("RoutedActor", requests, score=True)
    targets = [PREVIOUS["make_target"](cards[uid], arm, response, requests[uid, arm], packets[uid, arm], "INDEPENDENT")
               for (uid, arm), response in answers.items()]

    def score(stage, wires, _cache=None):
        return runner.stage(stage, {k: {**wire, "model": ALIAS} for k, wire in wires.items()}, score=True)

    PARENT["grading"](targets, score)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": targets, "dispatch": runner.stats,
                                           "ledger": runner.ledger})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "run"))
    args = p.parse_args()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    pin = PRIVATE / "FROZEN.json"
    with PROBE.runner_lock(RUN / "runner.lock"):
        if args.action == "freeze":
            plan = prepare()
            PROBE.freeze(pin, plan)
            print(json.dumps({"tasks": Counter(r["domain"] for r in plan["cards"]),
                              "specialist_calls_before_archive": sum(map(len, plan["schedule"].values())),
                              "freeze_sha256": sha(plan)}, sort_keys=True), flush=True)
            return
        plan = READ(pin)
        if plan["files"] != files() or plan["service"] != PROBE.read_reference()[1]:
            raise ValueError("Current specialist or service configuration changed")
        if not (PRIVATE / "SETTLED.json").exists():
            run(plan)


if __name__ == "__main__":
    main()
