"""Package frozen applicable-preference answers for an offline blinded audit."""

from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path
import random
import re

from rationale_role_audit import ARMS, HERE, digest, read


ANSWER_MARK = "QAMC-NATIVE-EVOLUTION-EXACT-ANSWER-SLOT-V1"


def verified_wire(receipt, service):
    record = read(receipt)
    wire = read(receipt.with_name("request.json"))
    if (record["status"] != "OK" or record["reference_config_sha256"] != service
            or digest(wire) != record["request_sha256"]):
        raise ValueError("Invalid frozen receipt")
    return wire


def scored_wire(card, answer):
    frame = card["score_frames"]["DetailedJudge"]
    if sum(m["content"].count(ANSWER_MARK) for m in frame["messages"]) != 1:
        raise ValueError("Unexpected scoring frame")
    if ANSWER_MARK in answer:
        raise ValueError("Answer includes the scoring placeholder")
    messages = [
        dict(m, content=m["content"].replace(ANSWER_MARK, answer))
        for m in frame["messages"]
    ]
    return dict(frame, messages=messages, model="qwen3.8-flash")


def development_run(repo):
    run = repo / "runs" / HERE.parent.name / HERE.name
    freeze = read(run / "private/FROZEN.json")
    cards = read(run.parent / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    return run, freeze, cards


def terminal_writer_receipts(run, uids):
    writers = {}
    for path in sorted(run.glob("Generation*Batch*/visible/*/record.json")):
        unit = read(path)["unit"]
        uid, arm = unit["root_id"], unit["method"]
        if uid in uids and arm in ARMS:
            step = int(path.parents[2].name.split("Batch")[0].removeprefix("Generation"))
            if (uid, arm) not in writers or step > writers[uid, arm][0]:
                writers[uid, arm] = (step, path)
    return {key: path for key, (_, path) in writers.items()}


def frozen_cases(repo):
    run, freeze, cards = development_run(repo)
    service = freeze["service"]
    roles_by_uid = {}
    for uid, expected in freeze["cases"]:
        card = cards[uid]
        if digest(card) != expected or card["domain"] != "RPEval":
            raise ValueError("Frozen development card did not match")
        roles, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)",
                            card["score_frames"]["DetailedJudge"]["messages"][1]["content"])
        if len(roles) != len(card["sources"]):
            raise ValueError("Recorded role count did not match sources")
        if set(roles) & {"B", "C"}:
            roles_by_uid[uid] = roles
    role_counts = Counter("".join(roles_by_uid.values()))
    if (len(roles_by_uid), role_counts["B"], role_counts["C"]) != (14, 13, 14):
        raise ValueError("Unexpected audit roster")
    if len({cards[uid]["group"] for uid in roles_by_uid}) != 14:
        raise ValueError("Audit roster is not source-separated")

    writers = terminal_writer_receipts(run, roles_by_uid)
    score_hashes = set()
    for path in (run / "DetailedJudge/visible").glob("*/record.json"):
        uid = read(path)["unit"]["root_id"]
        if uid in roles_by_uid:
            score_hashes.add((uid, digest(verified_wire(path, service))))

    for uid, roles in roles_by_uid.items():
        card = cards[uid]
        sources = [{"source": i, "text": row["text"]} for i, row in
                   enumerate(card["sources"], 1)]
        targets = [
            {"source": i, "role": {"B": "support", "C": "drive"}[role]}
            for i, role in enumerate(roles, 1) if role in {"B", "C"}
        ]
        answers, exposure = {}, {}
        for arm in ARMS:
            receipt = writers[uid, arm]
            writer = verified_wire(receipt, service)
            answer = read(receipt.with_name("response.json"))["answer"]
            if (uid, digest(scored_wire(card, answer))) not in score_hashes:
                raise ValueError("Writer answer could not be bound to the saved score request")
            answers[arm] = answer
            exposure[arm] = [
                source["source"] for source in sources
                if any(source["text"] in m["content"]
                       or json.dumps(source["text"], ensure_ascii=False)[1:-1] in m["content"]
                       for m in writer["messages"])
            ]
        yield {"uid": uid, "group": card["group"], "task": card["task"], "sources": sources,
               "targets": targets, "answers": answers, "visible_verbatim": exposure}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("research_checkout", type=Path)
    parser.add_argument("private_output", type=Path)
    options = parser.parse_args()
    out = options.private_output.resolve()
    if any((path / ".git").exists() for path in out.parents):
        parser.error("Write private packets outside all Git checkouts")
    cases = list(frozen_cases(options.research_checkout.resolve()))
    os.umask(0o077)
    out.mkdir(mode=0o700)
    first_rng = random.Random(89521)
    arm_order = {
        case["uid"]: first_rng.sample(ARMS, len(ARMS)) for case in cases
    }
    key = {}
    for index, seed in enumerate((89521, 40873), 1):
        rng = random.Random(seed)
        ordered = rng.sample(cases, len(cases))
        packet = []
        reviewer_key = {}
        for number, case in enumerate(ordered, 1):
            case_id = f"R{index}-{number:02d}"
            arms = arm_order[case["uid"]]
            if index == 2:
                arms = arms[::-1]
            by_slot = dict(zip(("A", "B"), arms, strict=True))
            packet.append({"case": case_id, "task": case["task"], "history": case["sources"],
                           "assess": case["targets"],
                           "answers": {slot: case["answers"][arm] for slot, arm in by_slot.items()}})
            reviewer_key[case_id] = {
                "uid": case["uid"], "group": case["group"], "arms": by_slot,
                "visible_verbatim": case["visible_verbatim"],
            }
        (out / f"reviewer_{index}.json").write_text(json.dumps(packet, ensure_ascii=False, indent=2))
        key[str(index)] = reviewer_key
    (out / "coordinator_only.json").write_text(json.dumps(key, ensure_ascii=False, indent=2))
    print("Prepared two private blinded orders for 14 sources, 27 applicable positions, 28 answers.")


if __name__ == "__main__":
    main()
