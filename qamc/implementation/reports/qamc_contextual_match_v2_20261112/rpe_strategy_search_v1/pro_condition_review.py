"""Prepare a local score- and method-blind packet for the frozen Pro comparison."""
import argparse
from collections import Counter
import json
from pathlib import Path

from audit_conditions import strict_scope
from qamc.common import ROOT, dump, sha


HERE = Path(__file__).resolve().parent
RUNS = ROOT / "runs" / HERE.parent.name
STRATEGY = RUNS / HERE.name
COVERAGE = RUNS / "rpe_figure17_coverage_v1"
PRO = STRATEGY / "DeepSeekProOpen" / "private"
REVIEW = STRATEGY / "DeepSeekProConditionReview" / "private"
WORKSHEETS = "1560b1c48df9f650eb6417b84e42b410e18d02aabe7b6003e36b7941acc82b73"
CONTRACTS = ("COMMON", "FIGURE17")


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError(f"Frozen review artifact changed: {path.name}")
    else:
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        dump(path, value)


def scope():
    plan = read(PRO / "PLAN.json")
    plan_hash = sha(plan)
    if read(HERE / "DEEPSEEK_PRO_OPEN_INVENTORY.json")["plan_sha256"] != plan_hash:
        raise ValueError("The frozen Pro assignment differs from the published inventory")
    sheets = read(STRATEGY / "TrainingConstraints" / "private" / "SETTLED.json")
    exclusions = strict_scope(sheets, WORKSHEETS)
    assigned = {uid for uid, _, _ in plan["requests"]}
    scoped = {}
    for uid in sorted(assigned & sheets.keys()):
        strict = [row for src, row in (sheets[uid]["conditions"] or {}).items()
                  if (uid, src) not in exclusions]
        if strict:
            scoped[uid] = strict
    scope_pin = {"pro_plan_sha256": plan_hash, "worksheet_sha256": sha(sheets),
                 "actor_tasks": len(assigned), "worksheet_tasks": len(assigned & sheets.keys()),
                 "strict_conditions": scoped}
    return scope_pin


def actor_answers(plan):
    wires = {(uid, arm): wire for uid, arm, wire in plan["requests"]}
    seen, answers = set(), {}
    for path in (PRO.parent / "StrategyActor" / "visible").glob("*/record.json"):
        record = read(path)
        unit = record["unit"]
        key = unit["root_id"], unit["method"]
        if (key in seen or record["reference_config_sha256"] != plan["service"]
                or key not in wires or sha(wires[key]) != record["request_sha256"]
                or read(path.with_name("request.json")) != wires[key]):
            raise ValueError("Pro Actor receipt does not match the frozen request")
        if record["status"] not in ("UNISSUED", "PENDING_DELIVERY_UNKNOWN"):
            seen.add(key)
        if record["status"] == "OK":
            answer = read(path.with_name("response.json"))["answer"]
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Successful Pro receipt has no visible answer")
            answers[key] = answer
    if seen != wires.keys():
        raise ValueError("Pro Actor deliveries have not settled")
    return answers


def prepare_packet(pin):
    plan = read(PRO / "PLAN.json")
    if sha(plan) != pin["pro_plan_sha256"]:
        raise ValueError("The frozen Pro assignment changed")
    pro = actor_answers(plan)
    coverage_plan = read(COVERAGE / "private" / "PLAN.json")
    if sha(coverage_plan) != plan["parent"]:
        raise ValueError("Archived Actor sources changed since freeze")
    cards = coverage_plan["cards"]
    waves = {cards[uid]["wave"] for uid in pin["strict_conditions"]}
    saved = [read(COVERAGE / f"Wave{wave}" / "private" / "SETTLED.json") for wave in sorted(waves)]
    fingerprints = {
        (row["uid"], contract): result["answer_sha256"]
        for archive in saved for row in archive["report"]["rows"]
        for contract, result in row["methods"].items()
    }
    packet, key = {}, {}
    missing = Counter()
    for uid, conditions in pin["strict_conditions"].items():
        case = cards[uid]
        task = json.loads(case["wires"]["COMMON"]["messages"][-1]["content"])
        originals = {row["memory_id"]: row["text"] for row in task.pop("source_evidence")}
        task.pop("preference_use_policy")
        if any(row["quote"] not in originals[row["source_id"]] for row in conditions):
            raise ValueError("Worksheet evidence differs from the Actor source")
        arms = {("PRO", contract): pro[uid, contract] for contract in CONTRACTS if (uid, contract) in pro}
        for archive in saved:
            for u, contract, answer in archive["answers"]:
                if u == uid and contract in CONTRACTS:
                    arm = "FLASH", contract
                    if arm in arms or fingerprints[uid, contract] != sha(answer):
                        raise ValueError("Saved Flash response does not match the archive")
                    arms[arm] = answer
        expected = {(model, contract) for model in ("FLASH", "PRO") for contract in CONTRACTS}
        missing.update(model for model, _ in expected.difference(arms))
        task_id = sha(["pro-condition-task", pin["pro_plan_sha256"], uid])[:12]
        blind_answers = {}
        for arm, answer in arms.items():
            checksum = sha(answer)
            code = sha(["pro-condition-answer", task_id, arm])[:12]
            blind_answers[code] = answer
            key[code] = {"uid": uid, "model": arm[0], "contract": arm[1], "answer_sha256": checksum}
        packet[task_id] = {"task": task, "conditions": conditions,
                           "answers": dict(sorted(blind_answers.items()))}
    save(REVIEW / "BLIND_PACKET.json", packet)
    save(REVIEW / "ANSWER_KEY.json", key)
    return {"reviewable_answers": len(key), "missing_answers": dict(missing), "cloud_requests": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "packet"))
    args = parser.parse_args()
    pin = scope()
    path = REVIEW / "PLAN.json"
    if args.action == "freeze":
        save(path, pin)
        print(json.dumps({"sha256": sha(pin), "strict_tasks": len(pin["strict_conditions"]),
                          "strict_conditions": sum(map(len, pin["strict_conditions"].values())),
                          "worksheets": pin["worksheet_tasks"], "actors": pin["actor_tasks"],
                          "cloud_requests": 0}, sort_keys=True))
        return
    if read(path) != pin:
        raise ValueError("The answer-blind review scope changed")
    print(json.dumps(prepare_packet(pin), sort_keys=True))


if __name__ == "__main__":
    main()
