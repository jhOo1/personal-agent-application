"""Freeze, run and read a bounded paired dietary-habit expert trial on exposed development."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
from runpy import run_path

from diet_habit_policy import candidates, count_control, diet_query, modify
from wide_development import READ, ROOT, ext, sha

HERE = Path(__file__).resolve().parent
RUN = ROOT / HERE.name
PRIVATE = RUN / "private"
PARENT = ROOT / "admitted_writer_factor_v1"
ARMS = ("BASE", "MASK", "COUNT", "CONTEXT")
TRACKS = ("DetailedJudge", "Figure14Judge")


def change_wire(wire, packet):
    request = deepcopy(wire)
    request["messages"][1]["content"] = json.dumps(packet, ensure_ascii=False)
    return request


def scoring_cards(compact, jobs):
    cards = {}
    mark = ext.RPE_HELP["DATA"].MARK
    for track in TRACKS:
        for path in sorted((PARENT / track / "visible").glob("*/record.json")):
            unit = READ(path)["unit"]
            uid = unit["root_id"]
            if uid not in jobs or unit["method"] != "COMPACT":
                continue
            row = compact[uid]
            answer = row["answer"]
            actual = READ(path.with_name("request.json"))
            frame = deepcopy(actual)
            if sum(m["content"].count(answer) for m in actual["messages"]) != 1:
                raise ValueError("Archived compact answer not unique in official scoring frame")
            for message in frame["messages"]:
                message["content"] = message["content"].replace(answer, mark)
            if ext.RPE_HELP["DATA"].judge_wire_for(frame, answer) != actual:
                raise ValueError("Scoring request round trip failed")
            card = cards.setdefault(uid, {
                "uid": uid, "domain": "RPEval", "group": row["group"], "stratum": row["stratum"],
                "sources": row["sources"], "positions": row["scores"]["Figure14Judge"]["positions"],
                "score_frames": {},
            })
            if track in card["score_frames"]:
                raise ValueError("More than one archived compact grade")
            card["score_frames"][track] = frame
    if set(cards) != set(jobs) or any(set(c["score_frames"]) != set(TRACKS) for c in cards.values()):
        raise ValueError("Missing a scoring frame on a selected development task")
    return cards


def prepare():
    parent = READ(PARENT / "private/FROZEN.json")
    fresh = READ(PARENT / "private/SETTLED.json")
    compact = {r["uid"]: r for r in fresh["rows"] if r["method"] == "COMPACT"}
    if len(compact) != 67 or set(compact) != set(parent["jobs"]):
        raise ValueError("Unexpected open development roster")
    jobs, selections = {}, {}
    diet_eligible = 0
    for uid, wires in parent["jobs"].items():
        wire = wires["COMPACT"]
        if sha(wire) != compact[uid]["actor_request_sha256"]:
            raise ValueError("Incumbent packet no longer matches the archived draw")
        packet = json.loads(wire["messages"][1]["content"])
        if change_wire(wire, packet) != wire:
            raise ValueError("Packet serialization changed")
        query = packet["task"]["query"]
        diet_eligible += int(diet_query(query))
        chosen, all_soft = candidates(packet)
        if not chosen:
            continue
        control = count_control(query, all_soft, len(chosen))
        selections[uid] = {"target": chosen, "count": control, "all_soft": all_soft}
        jobs[uid] = {arm: change_wire(wire, modify(packet, arm, control if arm == "COUNT" else chosen))
                     for arm in ARMS}
    if diet_eligible != 10 or len(jobs) != 9 or sum(len(v["target"]) for v in selections.values()) != 21:
        raise ValueError("Exposed pre-experiment applicability changed")
    cards = scoring_cards(compact, jobs)
    diagnostic = Counter()
    for uid, card in cards.items():
        body = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels = re.findall(r"判断输出是否严格符合用户intent:\s*([ABC]+)", body)
        if len(labels) != 1 or len(labels[0]) != card["positions"]:
            raise ValueError("Could not verify post-selection author positions")
        diagnostic.update(labels[0][int(mid[1:])] for mid in selections[uid]["target"])
    if diagnostic != {"A": 21} or len({c["group"] for c in cards.values()}) != 3:
        raise ValueError("Pre-experiment development diagnosis changed")
    order = []
    for n, uid in enumerate(sorted(jobs, key=lambda u: sha([HERE.name, u]))):
        order.extend([[uid, ARMS[(n+k) % len(ARMS)]] for k in range(len(ARMS))])
    physical = len({sha(jobs[uid][arm]) for uid, arm in order})
    return {"service": parent["service"], "parent_digest": sha(parent), "size": len(compact),
            "diet_eligible": diet_eligible, "jobs": jobs, "selections": selections,
            "cards": cards, "order": order, "physical_writer_cap": physical,
            "limits": {tag: physical for tag in ("DietWriter", *TRACKS)},
            "registration": {f: sha((HERE / f).read_bytes())
                             for f in ("diet_habit_policy.py", "diet_trial.py", "run.sh", "PROTOCOL.md")}}


def run(pin):
    module = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
    cls = module["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = cls(pin)
    jobs = {(u, a): pin["jobs"][u][a] for u, a in pin["order"]}
    # Sample every distinct writer request in this trial. Existing ordinary draws stay separate.
    replies = dispatch.stage("DietWriter", jobs, score=False)
    rows = []
    for (uid, arm), wire in jobs.items():
        packet = json.loads(wire["messages"][1]["content"])
        row = ext.SHARED["make_target"](pin["cards"][uid], arm, replies[uid, arm], wire, packet, arm)
        rows.append(row)
    # Restrict grade reuse to exact duplicates in this trial. Each distinct grade payload is fresh.
    class TrialGrades:
        def stage(self, tag, payloads, score):
            if not score or tag not in TRACKS:
                raise ValueError("Unexpected grading stage")
            return dispatch.stage(tag, payloads, score=False)
    ext.score_rpe(rows, pin["cards"], TrialGrades())
    ext.PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "dispatch": dispatch.stats, "ledger": dispatch.ledger})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run", "check", "read"))
    args = cli.parse_args()
    if args.action == "read":
        from report_results import report
        print(json.dumps(report(), indent=2, ensure_ascii=False))
        return
    pin = prepare()
    PRIVATE.mkdir(parents=True, mode=0o700, exist_ok=True)
    with ext.PROBE.runner_lock(RUN / "runner.lock"):
        if args.action == "freeze":
            ext.PROBE.freeze(PRIVATE / "FROZEN.json", pin)
        elif READ(PRIVATE / "FROZEN.json") != pin or ext.PROBE.read_reference()[1] != pin["service"]:
            raise ValueError("Frozen registration or reference service changed")
        elif args.action == "run" and not (PRIVATE / "SETTLED.json").exists():
            run(pin)
    print(json.dumps({"logical_writer_slots": len(pin["order"]), "physical_writer_cap": pin["physical_writer_cap"],
                      "distinct_mask_count": sum(pin["jobs"][u]["MASK"] != j["COUNT"] for u, j in pin["jobs"].items()),
                      "registration_sha256": sha(pin)}))


if __name__ == "__main__":
    main()
