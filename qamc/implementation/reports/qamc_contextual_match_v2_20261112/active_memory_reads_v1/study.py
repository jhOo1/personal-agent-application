"""Freeze and compare static and observation-conditioned fixed-pool reading."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference

import inventory
import lexical
import read_prompts as prompts


HERE = Path(__file__).resolve().parent
RUN = inventory.RUNS / HERE.name
PRIVATE = RUN / "private"
CORE = inventory.CORE
TRACKS = inventory.TRACKS
SCORE = inventory.SCORE
SCOPE = run_path(str(HERE.parent / "scoped_constructive_planning_v1/study.py"))
PROBE = SCOPE["PROBE"]
ARMS = ("NATIVE", "STATIC", "ACTIVE", "FREE", "MEMGATE", "FULL")
LIMITS = {"First": 14, "Second": 28, "FreePlan": 14, "FreeChoice": 14,
          "Writer": 84, "DetailedJudge": 84, "Figure14Judge": 84}
FILES = ("study.py", "inventory.py", "read_prompts.py", "lexical.py", "PROTOCOL.md", "run.sh")


def freeze(service):
    cards, template = inventory.prepare(service)
    if len(cards) != 14 or len({r["group"] for r in cards.values()}) != 14:
        raise ValueError("Pilot panel must have fourteen distinct source groups")
    return {"cards": cards, "template": template, "service": service, "limits": LIMITS,
            "code": {name: sha((HERE / name).read_bytes()) for name in FILES}}


def request(case, prompt, payload):
    return dict(case["writer"], messages=[{"role": "system", "content": prompt},
          {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])


def checked_query(text):
    if not isinstance(text, str) or len(text) > 180:
        raise ValueError("Query type or length")
    return text.strip()


def first_plan(raw):
    if set(raw) != {"first", "second"}:
        raise ValueError("Invalid first query response object")
    first, second = (checked_query(raw[k]) for k in ("first", "second"))
    if not first and second:
        raise ValueError("No second query after abstention")
    return {"first": first, "second": second}


def second_plan(raw, allowed, has_first):
    if set(raw) != {"keep_first", "action", "query"}:
        raise ValueError("Invalid second query response object")
    keep, action = raw["keep_first"], raw["action"]
    query = checked_query(raw["query"])
    if type(keep) is not bool or keep and not has_first or action not in allowed:
        raise ValueError("Invalid use or query action")
    if bool(query) != (action == "rewrite"):
        raise ValueError("Inconsistent query action")
    return {"keep_first": keep, "action": action, "query": query}


def chosen_ids(raw, memory, planning=False):
    if set(raw) != ({"ids", "reason"} if planning else {"ids"}):
        raise ValueError("Unexpected choice response")
    ids = raw["ids"]
    if not isinstance(ids, list) or len(ids) > 2 or any(not isinstance(i, str) for i in ids):
        raise ValueError("Invalid choice count or identity")
    if len(ids) != len(set(ids)) or set(ids) - {r["memory_id"] for r in memory}:
        raise ValueError("Unknown or redundant choice")
    if planning and (not isinstance(raw["reason"], str) or len(raw["reason"]) > 400):
        raise ValueError("Invalid explanation")
    return raw


def unpack(receipt, validate):
    if receipt["status"] != "OK":
        return None, receipt["status"]
    try:
        return validate(parse_object(receipt["answer"])), "OK"
    except (AttributeError, KeyError, TypeError, ValueError):
        return None, "INVALID_CONTRACT"


def final_wire(case, ids, template):
    if not ids:
        return case["writer"]
    wire = case["full_wire"]
    body = json.loads(wire["messages"][-1]["content"])
    kept = set(ids)
    for key in ("source_evidence", "preference_use_policy"):
        body[key] = [row for row in body[key] if row["memory_id"] in kept]
        if len(body[key]) != len(kept):
            raise ValueError("Selection is not a subset of the recorded request")
    changed = dict(wire, messages=[wire["messages"][0],
        {"role": "user", "content": json.dumps(body, ensure_ascii=False)}])
    return inventory.RANK["FIGURE"]["actor_pair"](changed, True, template)["FIGURE17"]


def read_paths(dispatch, cards):
    trace = {uid: {} for uid in cards}
    first = dispatch.stage("First", {(uid, "SHARED"): request(case, prompts.FIRST, case["task"])
                                     for uid, case in cards.items()})
    jobs, allowed, exposures = {}, {}, {}
    for (uid, _), receipt in first.items():
        plan, status = unpack(receipt, first_plan)
        trace[uid]["first_status"] = status
        if status != "OK":
            continue
        if not plan["first"]:
            for arm in ("STATIC", "ACTIVE"):
                exposures[uid, arm] = ()
                trace[uid][arm] = {"status": "NO_READ", "ids": []}
            continue
        case = cards[uid]
        returned = lexical.find(plan["first"], case["memory"])
        trace[uid].update(plan=plan, first=returned)
        for arm in ("STATIC", "ACTIVE"):
            actions = ["stop"]
            if plan["second"]:
                actions.append("planned")
            if arm == "ACTIVE":
                actions.append("rewrite")
            allowed[uid, arm] = actions
            jobs[uid, arm] = request(case, prompts.SECOND, {**case["task"], **plan,
                "first_observation": returned, "allowed": actions})
    follow = dispatch.stage("Second", jobs)
    for (uid, arm), reply in follow.items():
        returned = trace[uid]["first"]
        choice, status = unpack(reply, lambda v: second_plan(v, allowed[uid, arm], returned is not None))
        branch = trace[uid][arm] = {"status": status}
        if status != "OK":
            continue
        query = {"stop": "", "planned": trace[uid]["plan"]["second"], "rewrite": choice["query"]}[choice["action"]]
        old = [returned["memory_id"]] if returned else []
        second = lexical.find(query, cards[uid]["memory"], old) if query else None
        selected = old if choice["keep_first"] else []
        if second is not None:
            selected.append(second["memory_id"])
        exposures[uid, arm] = tuple(selected)
        branch.update(choice=choice, executed_query=query, return_id=second["memory_id"] if second else None,
                      ids=selected)
    return exposures, trace


def free_paths(dispatch, cards, trace):
    payloads = {uid: {**case["task"], "memory": case["memory"]} for uid, case in cards.items()}
    start = dispatch.stage("FreePlan", {(uid, "FREE"): request(cards[uid], prompts.FREE_PLAN, payload)
                                       for uid, payload in payloads.items()})
    second = {}
    exposures = {}
    for (uid, arm), reply in start.items():
        plan, status = unpack(reply, lambda v: chosen_ids(v, cards[uid]["memory"], planning=True))
        trace[uid]["free_plan_status"] = status
        if status == "OK":
            second[uid, arm] = request(cards[uid], prompts.FREE_CHOICE, {**payloads[uid], "prior_plan": plan})
    for (uid, arm), reply in dispatch.stage("FreeChoice", second).items():
        chosen, status = unpack(reply, lambda v: chosen_ids(v, cards[uid]["memory"]))
        trace[uid]["free_choice_status"] = status
        if status == "OK":
            exposures[uid, arm] = tuple(chosen["ids"])
    return exposures


def run(plan):
    cards, template = plan["cards"], plan["template"]
    # Reuse the previous matched runner. This module runs in its own process.
    SCOPE["Dispatch"].__init__.__globals__.update(RUN=RUN, PRIVATE=PRIVATE)
    dispatch = SCOPE["Dispatch"](plan)
    exposures, trace = read_paths(dispatch, cards)
    exposures.update(free_paths(dispatch, cards, trace))
    for uid, case in cards.items():
        exposures[uid, "NATIVE"] = ()
        exposures[uid, "MEMGATE"] = tuple(case["memgate"])
        exposures[uid, "FULL"] = tuple(item["memory_id"] for item in case["memory"])
    jobs, inherited = {}, {}
    hashes = {}
    for (uid, arm), ids in exposures.items():
        case = cards[uid]
        wire = final_wire(case, ids, template)
        fingerprint = hashes[uid, arm] = sha(wire)
        old = next((v for label in ("native", "full") if (v := case.get(label))
                    and v["wire"] == fingerprint), None)
        if old is None:
            jobs[uid, arm] = wire
        else:
            inherited[uid, arm] = old
    PROBE.freeze(PRIVATE / "EXPOSURE.json", {"reads": trace, "arms": [
        [*key, sorted(value), hashes[key]] for key, value in exposures.items()]})
    emitted = dispatch.stage("Writer", jobs, score=True)
    answers = {key: old["answer"] for key, old in inherited.items()}
    answers.update({key: item["answer"] for key, item in emitted.items() if item["status"] == "OK"})
    PROBE.freeze(PRIVATE / "ANSWERS.json", [[*key, answer] for key, answer in answers.items()])
    grades = {t: dispatch.stage(t, {key: CORE.judge_wire_for(cards[key[0]]["frames"][t], answer)
                                    for key, answer in answers.items() if key not in inherited}, score=True)
              for t in TRACKS}
    rows = []
    for uid, case in cards.items():
        row = {k: case[k] for k in ("group", "stratum", "positions", "bank")}
        row.update(uid=uid, arms={}, historical_native=case.get("historical_native", {}).get("scores"))
        for arm in ARMS:
            key = (uid, arm)
            old = inherited.get(key)
            row["arms"][arm] = {"actor": "OK" if old else emitted.get(key, {}).get("status", "UNISSUED"),
                "inherited": bool(old), "ids": exposures.get(key), "wire": hashes.get(key),
                "scores": {t: old["scores"][t] if old else
                           SCORE(grades[t][key], case["positions"], t) if key in grades[t] else None
                           for t in TRACKS}}
        rows.append(row)
    PROBE.freeze(PRIVATE / "SETTLED.json", {"rows": rows, "ledger": dispatch.ledger,
                                           "dispatch": dispatch.stats})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    args = parser.parse_args()
    PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with PROBE.runner_lock(RUN / "runner.lock"):
        marker = PRIVATE / "FROZEN.json"
        service = read_reference()[1]
        if args.action == "freeze":
            plan = freeze(service)
            PROBE.freeze(marker, plan)
            print({"panel_sha256": sha(plan), "tasks": len(plan["cards"]),
                   "assigned_positions": sum(r["positions"] for r in plan["cards"].values()),
                   "strata": dict(Counter(r["stratum"] for r in plan["cards"].values())),
                   "archive": dict(Counter(r["bank"] for r in plan["cards"].values())),
                   "native_same_service": sum("native" in r for r in plan["cards"].values())})
        else:
            plan = CORE.READ(marker)
            if plan["service"] != service or any(
                    sha((HERE / name).read_bytes()) != h for name, h in plan["code"].items()):
                raise ValueError("The service or approved input contract changed")
            if not (PRIVATE / "SETTLED.json").is_file():
                run(plan)


if __name__ == "__main__":
    main()
