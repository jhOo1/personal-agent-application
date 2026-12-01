"""Extend the verified Qwen grader to the entire fixed Figure 17 answer allocation."""
import argparse
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
PILOT = run_path(str(HERE.parent / "qwen_fixed_judge_crossover_v1" / "trial.py"))
DATA, PROBE, ARMS, TRACKS, WIDE, READ, sha = (PILOT[k] for k in (
    "DATA", "PROBE", "ARMS", "TRACKS", "WIDE", "READ", "sha"))
RUN = DATA.ROOT / HERE.name
PRIVATE = RUN / "private"
FILES = ("trial.py", "PROTOCOL.md", "run.sh")


def hashes():
    return {name: sha((HERE / name).read_bytes()) for name in FILES}


def prepare(service):
    origin = READ(WIDE / "FROZEN.json")
    if origin["service"] != service or len(origin["cards"]) != 178:
        raise ValueError("The original fixed Figure 17 allocation changed")
    answers = {(uid, arm): answer for uid, arm, answer in READ(WIDE / "ANSWERS.json")}
    cards, packets = {}, []
    for uid, source in origin["cards"].items():
        cards[uid] = {key: source[key] for key in ("group", "stratum", "positions", "history_open")}
        for track in TRACKS:
            frame = source["frames"].get(track)
            if frame is None:
                continue
            if frame["model"] != "gpt-4.1":
                raise ValueError("The original score frame changed")
            for arm in ARMS:
                answer = answers.get((uid, arm))
                if answer is None:
                    continue
                old = DATA.judge_wire_for(frame, answer)
                packets.append([uid, track, arm, sha(answer), sha(old), {**old, "model": PILOT["JUDGE"]}])
    pilot = READ(DATA.ROOT / "qwen_fixed_judge_crossover_v1/private/FROZEN.json")
    encoded = {tuple(row[:5]): row[5] for row in packets}
    if any(encoded[tuple(row[:5])] != row[5] for row in pilot["wires"]):
        raise ValueError("Pilot bytes changed")
    return {"cards": cards, "wires": packets, "service": service, "origin": sha(origin),
            "limits": {t: sum(row[1] == t for row in packets) for t in TRACKS}, "code": hashes()}


def run(plan):
    scope = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    dispatch_type = scope["Dispatch"]
    dispatch_type.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatcher = dispatch_type(plan)
    rows = [{"uid": uid, **case, "arms": {arm: {"scores": dict.fromkeys(TRACKS)} for arm in ARMS}}
            for uid, case in plan["cards"].items()]
    by_id = {r["uid"]: r for r in rows}
    for track in TRACKS:
        # Use the shared exact-service archive census before dispatching this track.
        # Store the completed track before the next one so a resume never repeats it.
        path = PRIVATE / f"{track}_EXACT_SCORE_CELLS.json"
        if not path.is_file():
            channel = {(uid, arm): wire for uid, kind, arm, _, _, wire in plan["wires"] if kind == track}
            receipts = dispatcher.stage(track, channel, score=True)
            PROBE.freeze(path, {"scores": [[uid, arm, PILOT["CROSS"]["score"](
                receipt, by_id[uid]["positions"], track)] for (uid, arm), receipt in receipts.items()],
                "dispatch": dispatcher.stats[track]})
        saved = READ(path)
        for uid, arm, grade in saved["scores"]:
            by_id[uid]["arms"][arm]["scores"][track] = grade
        dispatcher.stats[track] = saved["dispatch"]
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "dispatch": dispatcher.stats})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run"))
    args = cli.parse_args()
    service = PILOT["read_reference"]()[1]
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with PROBE.runner_lock(RUN / "runner.lock"):
        pin = PRIVATE / "FROZEN.json"
        if args.action == "freeze":
            plan = prepare(service)
            PROBE.freeze(pin, plan)
            print(json.dumps({"tasks": len(plan["cards"]), "logical": len(plan["wires"]),
                              "distinct_before_reuse": len({sha(r[5]) for r in plan["wires"]}),
                              "positions": sum(r["positions"] for r in plan["cards"].values()),
                              "freeze_sha256": sha(plan)}, sort_keys=True), flush=True)
            return
        plan = READ(pin)
        if plan["service"] != service or plan["code"] != hashes():
            raise ValueError("Frozen protocol or service drifted")
        if not (PRIVATE / "SETTLED.json").is_file():
            run(plan)


if __name__ == "__main__":
    main()
