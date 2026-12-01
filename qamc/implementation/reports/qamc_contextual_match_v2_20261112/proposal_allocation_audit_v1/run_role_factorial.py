"""Run only the new crossed role packets with the original evaluation frames."""
import argparse
from collections import Counter
import json
from runpy import run_path

from role_factorial import GENERAL, HERE, ROOT, packet, prepare, read, sha


CONTROL = run_path(str(HERE.parent / "generalist_compute_control_v1/trial.py"))
PROBE, SHARED = CONTROL["PROBE"], CONTROL["PREVIOUS"]
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
LIMITS = {"RoleActor": 12, "RPEvalJudge": 2, "BenchAttrs": 0, "PersistNative": 10}


def freeze():
    plan, eligibility = prepare()
    if (eligibility["new_actor_wires"] > LIMITS["RoleActor"]
            or eligibility["cases"] != {"RPEval": 1, "PersistBench": 5}):
        raise ValueError("Frozen factorial coverage changed")
    if plan["service"] != PROBE.read_reference()[1]:
        raise ValueError("Original service configuration changed")
    pin = {"source": sha(plan), "limits": LIMITS, "service": plan["service"],
           "protocol_sha256": sha((HERE / "FACTORIAL_PROTOCOL.md").read_bytes()),
           "runner_sha256": sha((HERE / "run_role_factorial.py").read_bytes())}
    return pin, plan


def run(pin, plan):
    shared_dispatch = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))["Dispatch"]
    shared_dispatch.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = shared_dispatch(pin)
    source = {c["uid"]: c for c in read(GENERAL / "private/FROZEN.json")["cards"]}
    jobs = {(c["uid"], arm): wire for c in plan["cases"] for arm, wire in c["alternatives"].items()}
    received = dispatch.stage("RoleActor", jobs, score=True)
    targets = []
    for key, reply in received.items():
        uid, arm = key
        targets.append(SHARED["make_target"](source[uid], arm, reply, jobs[key], packet(jobs[key]), arm))
    CONTROL["grade_qwen"](targets, dispatch)
    PROBE.freeze(PRIVATE / "ROLE_FACTORIAL_SETTLED.json",
                 {"rows": targets, "dispatch": dispatch.stats, "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "freeze", "run"))
    args = parser.parse_args()
    pin, plan = freeze()
    if args.action != "check":
        with PROBE.runner_lock(RUN / "runner.lock"):
            path = PRIVATE / "ROLE_FACTORIAL_REGISTRATION.json"
            if args.action == "freeze":
                PROBE.freeze(PRIVATE / "ROLE_FACTORIAL.json", plan)
                PROBE.freeze(path, pin)
            elif pin != read(path) or plan != read(PRIVATE / "ROLE_FACTORIAL.json"):
                raise ValueError("The factorial replay no longer matches frozen inputs")
            elif not (PRIVATE / "ROLE_FACTORIAL_SETTLED.json").is_file():
                run(pin, plan)
    print(json.dumps({"cases": Counter(c["domain"] for c in plan["cases"]),
                      "actor_call_cap": pin["limits"]["RoleActor"], "freeze_sha256": sha(pin)}, sort_keys=True))


if __name__ == "__main__":
    main()
