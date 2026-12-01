"""Score archived RPEval answers with the common Qwen judge, without regenerating them."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference


HERE = Path(__file__).resolve().parent
RANK = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/study.py"))
PROBE, DATA, CROSS, TRACKS = (RANK[key] for key in ("PROBE", "data", "CROSSOVER", "TRACKS"))
READ = DATA.READ
WIDE = DATA.ROOT / "figure17_memgate_wide_v1" / "private"
RUN = DATA.ROOT / HERE.name
PRIVATE = RUN / "private"
ARMS = ("NATIVE", "MEMGATE", "FULL")
JUDGE = "qwen3.8-flash"
PER_STRATUM = 4
CODE = ("trial.py", "PROTOCOL.md", "run.sh")


def ordered_eligible(cards, answers):
    chosen, used = {}, set()
    ordered = sorted(cards, key=lambda uid: sha(["common-qwen-fixed-judge-v1", cards[uid]["group"], uid]))
    for stratum in "ABC":
        for uid in ordered:
            case = cards[uid]
            if (case["stratum"] != stratum or case["group"] in used or set(case["frames"]) != set(TRACKS)
                    or any((uid, arm) not in answers for arm in ARMS)):
                continue
            chosen[uid] = {key: case[key] for key in ("group", "stratum", "positions", "history_open")}
            used.add(case["group"])
            if sum(value["stratum"] == stratum for value in chosen.values()) == PER_STRATUM:
                break
        else:
            raise ValueError(f"Too few eligible groups in {stratum}")
    return chosen


def code_hashes():
    return {name: sha((HERE / name).read_bytes()) for name in CODE}


def freeze(service):
    origin = READ(WIDE / "FROZEN.json")
    if origin["service"] != service or len(origin["cards"]) != 178:
        raise ValueError("The Figure 17 source bank must match its frozen service and roster")
    answers = {(uid, arm): answer for uid, arm, answer in READ(WIDE / "ANSWERS.json")}
    cards = ordered_eligible(origin["cards"], answers)
    wires = []
    for uid in sorted(cards):
        case = origin["cards"][uid]
        for track in TRACKS:
            if case["frames"][track]["model"] != "gpt-4.1":
                raise ValueError("Expected the archived GPT-4.1 grading frame")
            for arm in ARMS:
                answer = answers[uid, arm]
                reference = DATA.judge_wire_for(case["frames"][track], answer)
                qwen = {**reference, "model": JUDGE}
                wires.append([uid, track, arm, sha(answer), sha(reference), qwen])
    return {"service": service, "cards": cards, "wires": wires, "origin": sha(origin),
            "limits": {track: len(cards) * len(ARMS) for track in TRACKS}, "code": code_hashes()}


def run(plan):
    scope = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatch_type = scope["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = dispatch_type(plan)
    rows = [{"uid": uid, **card, "arms": {arm: {"scores": {}} for arm in ARMS}}
            for uid, card in plan["cards"].items()]
    by_id = {row["uid"]: row for row in rows}
    for track in TRACKS:
        wires = {(uid, arm): wire for uid, t, arm, _, _, wire in plan["wires"] if t == track}
        receipts = dispatch.stage(track, wires, score=True)
        for (uid, arm), receipt in receipts.items():
            row = by_id[uid]
            row["arms"][arm]["scores"][track] = CROSS["score"](receipt, row["positions"], track)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "dispatch": dispatch.stats,
                                           "ledger": dispatch.ledger})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    service = read_reference()[1]
    pin = PRIVATE / "FROZEN.json"
    with PROBE.runner_lock(RUN / "runner.lock"):
        if args.action == "freeze":
            plan = freeze(service)
            PROBE.freeze(pin, plan)
            pairs = Counter(str(r["stratum"]) for r in plan["cards"].values())
            print(json.dumps({"allocation": pairs, "logical": len(plan["wires"]),
                              "distinct": len({sha(wire) for *_, wire in plan["wires"]}),
                              "plan_sha256": sha(plan)}, sort_keys=True), flush=True)
            return
        plan = READ(pin)
        if plan["service"] != service or plan["code"] != code_hashes():
            raise ValueError("Current code or service did not match the frozen comparison")
        if not (PRIVATE / "SETTLED.json").exists():
            run(plan)


if __name__ == "__main__":
    main()
