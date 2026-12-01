"""Run the wide same-writer crossover from frozen, exposed Figure 17 artifacts."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference

from wide_inventory import ARMS, CORE, CROSS, RANK, READ, TRACKS, assemble


HERE = Path(__file__).resolve().parent
RUN = CORE.ROOT / HERE.name
PRIVATE = RUN / "private"
PROBE = RANK["PROBE"]
FROZEN_FILES = ("study.py", "wide_inventory.py", "run.sh", "PROTOCOL.md")
LIMITS = {"Writer": 356, **{track: 356 for track in TRACKS}}


def inherited(case, arm):
    return "native" in case and case["wires"][arm] == case["wires"]["NATIVE"]


def run(plan):
    cards = plan["cards"]
    scope = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatch_type = scope["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(plan)
    keys = [(uid, arm) for uid, case in cards.items() for arm in ARMS if arm in case["wires"]]
    # The native result is the archived sample for this task, including its failures.
    jobs = {(uid, arm): cards[uid]["wires"][arm] for uid, arm in keys
            if arm != "NATIVE" and cards[uid]["wires"][arm] != cards[uid]["wires"]["NATIVE"]}
    receipts = dispatch.stage("Writer", jobs, score=True)
    answers, statuses = {}, {}
    for uid, arm in keys:
        case = cards[uid]
        key = (uid, arm)
        if inherited(case, arm):
            statuses[key] = "OK"
            answers[key] = case["native"]["answer"]
        elif key in receipts:
            statuses[key] = receipts[key]["status"]
            if statuses[key] == "OK":
                answers[key] = receipts[key]["answer"]
        else:
            statuses[key] = case["native_actor_status"]
    PROBE.freeze(PRIVATE / "ANSWERS.json", [[*key, answer] for key, answer in answers.items()])
    grades = {t: dispatch.stage(t, {
        (uid, arm): CORE.judge_wire_for(cards[uid]["frames"][t], answer)
        for (uid, arm), answer in answers.items()
        if not inherited(cards[uid], arm) and t in cards[uid]["frames"]
    }, score=True) for t in TRACKS}
    rows = []
    for uid, case in cards.items():
        row = {k: case[k] for k in ("group", "stratum", "positions", "history_open")}
        row.update(uid=uid, arms={})
        for arm in ARMS:
            key = (uid, arm)
            same = arm in case["wires"] and inherited(case, arm)
            row["arms"][arm] = {
                "actor": statuses.get(key, "MISSING_SELECTION"), "inherited_native": same,
                "wire_sha256": sha(case["wires"][arm]) if arm in case["wires"] else None,
                "scores": {t: case["native"]["grades"].get(t) if same else
                           CROSS["score"](grades[t][key], case["positions"], t)
                           if key in grades[t] else None for t in TRACKS},
            }
        rows.append(row)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "dispatch": dispatch.stats,
                                           "ledger": dispatch.ledger})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    parser.add_argument("--appendix", type=Path)
    args = parser.parse_args()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with PROBE.runner_lock(RUN / "runner.lock"):
        marker = PRIVATE / "FROZEN.json"
        service = read_reference()[1]
        code = {name: sha((HERE / name).read_bytes()) for name in FROZEN_FILES}
        if args.action == "freeze":
            if args.appendix is None:
                parser.error("freeze needs the previously pinned Figure 14 appendix")
            cards, _, incomplete = assemble(service, args.appendix)
            plan = {"cards": cards, "service": service, "limits": LIMITS, "code": code}
            PROBE.freeze(marker, plan)
            print(json.dumps({"tasks": len(cards), "incomplete": incomplete, "plan_sha256": sha(plan)},
                             sort_keys=True), flush=True)
            return
        plan = READ(marker)
        if plan["service"] != service or plan["code"] != code:
            raise ValueError("Service or frozen logic changed")
        if not (PRIVATE / "SETTLED.json").exists():
            run(plan)


if __name__ == "__main__":
    main()
