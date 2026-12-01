"""Run a paired construction trial on exposed RPEval sources."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference
from qamc_rpeval_formal_multi_run import initial_bodies

import construct
import prompts


HERE = Path(__file__).resolve().parent
OLD = run_path(str(HERE.parent / "rpe_rank_actor_cross_v1/study.py"))
CORE = OLD["data"]
ENGINE, PROBE = OLD["ENGINE"], OLD["PROBE"]
RUN = CORE.ROOT / HERE.name
PRIVATE = RUN / "private"
CROSS_RUN = OLD["RUN"] / "private"
TRACKS = OLD["TRACKS"]
ARMS = ("NATIVE", "DIRECT", "GRAPH", "SCOPED")
SUFFIXES = ("implicit/069", "explicit/147", "explicit/008", "implicit/094",
            "implicit/142", "implicit/070", "explicit/001", "explicit/129", "explicit/036")
FROZEN_FILES = ("study.py", "construct.py", "prompts.py", "run.sh", "PROTOCOL.md")
LIMITS = {"RPR_MLE": 2, "RPR_IPE": 2, "NativeActor": 2, "Proposal": 9, "Upper": 9,
          "ConstructActor": 27, "DetailedJudge": 29, "Figure14Judge": 29}


def prepare():
    service = read_reference()[1]
    pool = OLD["old_pool"](service)
    prior_plan = CORE.READ(CROSS_RUN / "FROZEN.json")
    prior_final = CORE.READ(CROSS_RUN / "SETTLED.json")
    prior_scores = {r["uid"]: r["arms"]["QQ"] for r in prior_final["rows"]}
    prior_answers = {uid: (answer, wire) for uid, arm, answer, wire
                     in CORE.READ(CROSS_RUN / "ANSWERS.json") if arm == "QQ"}
    if prior_plan["service"] != service:
        raise ValueError("Rank crossover service changed")
    cards = {}
    for suffix in SUFFIXES:
        candidates = [item for uid, item in pool.items() if uid.endswith("/" + suffix)]
        if len(candidates) != 1:
            raise ValueError(f"Expected one exposed task for {suffix}")
        row = candidates[0]
        uid = row["uid"]
        public = OLD["public_task"](row)
        case = {k: row[k] for k in ("group", "stratum", "positions", "frames", "writer")}
        case["public"] = public.payload()
        case["source_case"] = row["case"]
        if uid in prior_answers:
            answer, wire = prior_answers[uid]
            scores = prior_scores[uid]
            if (scores["wire"] != wire or scores["actor"] != "OK" or
                    prior_plan["cards"][uid]["frames"] != row["frames"] or
                    any(scores["scores"][t]["status"] != "OK" for t in TRACKS)):
                raise ValueError("Prior matched QQ receipt changed")
            case["native"] = {"answer": answer, "wire": wire, "scores": scores["scores"],
                              "reply_source": "rank_actor_cross"}
        else:
            case["estimators"] = dict(initial_bodies(public, "RPR_PAPER_FULL"))
        cards[uid] = case
    if (len(cards) != 9 or len({c["group"] for c in cards.values()}) != 8
            or sum(c["positions"] for c in cards.values()) != 56
            or sum("native" in c for c in cards.values()) != 7):
        raise ValueError("Frozen panel dimensions changed")
    return {"cards": cards, "service": service, "limits": LIMITS,
            "code": {f: sha((HERE / f).read_bytes()) for f in FROZEN_FILES}}


def wire(case, instruction, payload):
    request = dict(case["writer"],
        messages=[{"role": "system", "content": instruction},
                  {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])
    return request


class Dispatch:
    def __init__(self, freeze):
        self.identity = {"experiment_sha256": sha(freeze), "service_reference_sha256": freeze["service"]}
        self.ledger = []
        self.stats = {}
        ENGINE.RUN = PROBE.RUN = RUN
        ENGINE.OUT = PROBE.OUT = PRIVATE
        ENGINE.CAP = freeze["limits"]

    def stage(self, tag, jobs, score=False):
        representatives, links = {}, {}
        for key, request in jobs.items():
            fingerprint = (sha(request), None if score else key[0])
            links[key] = representatives.setdefault(fingerprint, key)
        physical = {key: jobs[key] for key in representatives.values()}
        cached = {}
        if score and physical:
            path = PRIVATE / f"{tag}_ARCHIVE.json"
            if not path.exists():
                saved = OLD["CROSSOVER"]["find_matching_service"](
                    physical, self.identity["service_reference_sha256"])
                PROBE.freeze(path, [[*key, val] for key, val in saved.items()])
            cached = {(uid, arm): row for uid, arm, row in CORE.READ(path)}
            if any(row["request_sha256"] != sha(physical[key]) for key, row in cached.items()):
                raise ValueError("Archived grade changed")
        fresh = {key: req for key, req in physical.items() if key not in cached}
        self.stats[tag] = {"logical": len(jobs), "new_dispatch_slots": len(fresh),
                           "archived_grades": len(cached)}
        if fresh:
            cached |= ENGINE.stage(tag, fresh, self.identity, True, self.ledger)
        return {key: cached[parent] for key, parent in links.items()}


def parse(receipt, validate):
    if receipt["status"] != "OK":
        return None, receipt["status"]
    try:
        return validate(parse_object(receipt["answer"])), "OK"
    except (KeyError, TypeError, ValueError, AttributeError):
        return None, "INVALID_CONTRACT"


def run(plan):
    cards = plan["cards"]
    dispatch = Dispatch(plan)
    native = {uid: case["native"] for uid, case in cards.items() if "native" in case}
    estimates = {role: dispatch.stage(role, {
        (uid, role): case["estimators"][role] for uid, case in cards.items() if uid not in native})
        for role in OLD["ESTIMATORS"]}
    baseline = {}
    statuses = {}
    for uid, case in cards.items():
        if uid in native:
            statuses[uid, "NATIVE"] = "OK"
            continue
        baseline_row = {**case, "case": case["source_case"]}
        result = OLD["compose"](baseline_row, {role: estimates[role][uid, role]
                                for role in OLD["ESTIMATORS"]})
        statuses[uid, "NATIVE"] = result["status"]
        if result["status"] == "OK":
            baseline[uid, "NATIVE"] = result["writer"]
    results = dispatch.stage("NativeActor", baseline)
    for (uid, arm), receipt in results.items():
        statuses[uid, arm] = receipt["status"]
        if receipt["status"] == "OK":
            native[uid] = {"answer": receipt["answer"], "wire": sha(baseline[uid, arm]),
                           "reply_source": "fresh"}

    requests = {(uid, "PROPOSE"): wire(case, prompts.PROPOSE, case["public"])
                for uid, case in cards.items()}
    received = dispatch.stage("Proposal", requests)
    proposals, upper = {}, {}
    for (uid, _), reply in received.items():
        value, status = parse(reply, lambda obj: construct.proposal(cards[uid]["public"], obj))
        statuses[uid, "PROPOSE"] = status
        if status == "OK":
            proposals[uid] = value
    received = dispatch.stage("Upper", {(uid, "UPPER"): wire(cards[uid], prompts.UPPER, value)
                                       for uid, value in proposals.items()})
    for (uid, _), reply in received.items():
        value, status = parse(reply, lambda obj: construct.proposed_upper(proposals[uid], obj))
        statuses[uid, "UPPER"] = status
        if status == "OK":
            upper[uid] = value

    states, wires = {}, {}
    for uid, outline in upper.items():
        for arm in ARMS[1:]:
            state = construct.author_state(proposals[uid], outline, scoped=arm == "SCOPED")
            states[uid, arm] = state
            rule = prompts.DIRECT if arm == "DIRECT" else prompts.GRAPH
            wires[uid, arm] = wire(cards[uid], f"{prompts.FINAL}\n\n{rule}",
                                   {**proposals[uid], "state": state})
    answers = {(uid, "NATIVE"): row["answer"] for uid, row in native.items()}
    received = dispatch.stage("ConstructActor", wires)
    rendered = {}
    for (uid, arm), receipt in received.items():
        statuses[uid, arm] = receipt["status"]
        if receipt["status"] != "OK":
            continue
        if arm == "DIRECT":
            answers[uid, arm] = receipt["answer"]
            continue
        state = states[uid, arm]
        value, status = parse(receipt, lambda obj: construct.structure(state, obj))
        statuses[uid, arm] = status
        if status == "OK":
            steps, mechanics = value
            answers[uid, arm] = construct.render(state, steps)
            rendered[uid, arm] = {"plan": steps, "mechanics": mechanics}
    PROBE.freeze(PRIVATE / "CONSTRUCTION.json", {
        "proposals": proposals, "upper": upper,
        "states": [[*key, val] for key, val in states.items()],
        "rendered": [[*key, val] for key, val in rendered.items()],
        "answers": [[*key, val] for key, val in answers.items()]})

    grades = {}
    for track in TRACKS:
        jobs = {key: CORE.judge_wire_for(cards[key[0]]["frames"][track], answer)
                for key, answer in answers.items()
                if key[1] != "NATIVE" or "scores" not in native[key[0]]}
        grades[track] = dispatch.stage(track, jobs, score=True)
    rows = []
    for uid, case in cards.items():
        arms = {}
        for arm in ARMS:
            cell = (uid, arm)
            arms[arm] = {"actor": statuses.get(cell, "UNISSUED"), "scores": {}}
            for t in TRACKS:
                if cell in grades[t]:
                    grade = OLD["CROSSOVER"]["score"](grades[t][cell], case["positions"], t)
                    arms[arm]["scores"][t] = grade
                elif arm == "NATIVE" and uid in native and "scores" in native[uid]:
                    arms[arm]["scores"][t] = native[uid]["scores"][t]
                else:
                    arms[arm]["scores"][t] = None
        rows.append({"uid": uid, "group": case["group"], "stratum": case["stratum"],
                     "positions": case["positions"], "arms": arms,
                     "proposal": statuses[uid, "PROPOSE"], "upper": statuses.get((uid, "UPPER"), "UNISSUED"),
                     "native_reply_source": native.get(uid, {}).get("reply_source"),
                     "admitted": len(proposals.get(uid, {}).get("task", {}).get("memories", ())),
                     "effects": {a: rendered[uid, a]["mechanics"] for a in ("GRAPH", "SCOPED")
                                 if (uid, a) in rendered}})
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "ledger": dispatch.ledger,
                                           "dispatch_counts": dispatch.stats})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    args = parser.parse_args()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with PROBE.runner_lock(RUN / "runner.lock"):
        marker = PRIVATE / "FROZEN.json"
        if args.action == "freeze":
            plan = prepare()
            PROBE.freeze(marker, plan)
            print({"fingerprint": sha(plan), "tasks": len(plan["cards"]),
                   "strata": dict(Counter(r["stratum"] for r in plan["cards"].values()))})
        else:
            plan = CORE.READ(marker)
            if (plan["service"] != read_reference()[1] or any(
                    sha((HERE / f).read_bytes()) != h for f, h in plan["code"].items())):
                raise ValueError("Frozen code or service changed")
            run(plan)


if __name__ == "__main__":
    main()
