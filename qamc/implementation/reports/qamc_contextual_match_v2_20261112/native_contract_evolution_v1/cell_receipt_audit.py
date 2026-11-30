"""Bind saved GEPA answers and scores to their exact model request receipts."""

import argparse
from collections import Counter, defaultdict
import json

import evolution_runner as core
from recover_partition_cache import OLD_PRIVATE, PRIVATE, RUN, archive_catalog


def current_receipts(folder, service):
    receipts = defaultdict(set)
    for path in folder.glob("*/visible/*/record.json"):
        record = core.READ(path)
        digest, status = record["request_sha256"], record["status"]
        if (record["reference_config_sha256"] != service
                or core.sha(core.READ(path.with_name("request.json"))) != digest):
            raise ValueError("corrected receipt has an invalid request or service binding")
        if status == "PENDING_DELIVERY_UNKNOWN":
            continue
        answer = core.READ(path.with_name("response.json"))["answer"] if status == "OK" else None
        receipts[digest].add((status, answer))
    return receipts


def instructions(mode):
    known = {core.SEED_HASH: core.SEED}
    for base in (OLD_PRIVATE, PRIVATE):
        for p in (base / mode / "proposals").glob("*.json"):
            text = core.READ(p)["candidate"]["execution"]
            known[core.sha(text)] = text
    return known


def verify_cell(row, card, instruction, archived, current, counts):
    def verify_request(wire, status, answer):
        digest = core.sha(wire)
        if digest in archived:
            record = archived[digest]
            if (status, answer) != (record["status"], record["answer"]):
                raise ValueError("cell result does not match the exact legacy receipt")
            counts["legacy_requests"] += 1
        else:
            if (status, answer) not in current.get(digest, ()):
                raise ValueError("cell result has no matching corrected request receipt")
            counts["corrected_requests"] += 1

    if row["uid"] != card["uid"]:
        raise ValueError("cell source differs from the frozen card")
    actor_status, answer = row["actor_status"], row["answer"]
    verify_request(core.original_writer(card, instruction), actor_status, answer)
    expected = set(card["judges"]) if actor_status == "OK" else set()
    if set(row["responses"]) != expected:
        raise ValueError("the cell's grader roster differs from the frozen scoring contract")
    for name, receipt in row["responses"].items():
        wire = core.judge_wire_for(card["judges"][name], answer)
        if core.sha(wire) != receipt["request_sha256"]:
            raise ValueError("grader request digest does not bind to the actual Actor answer")
        verify_request(wire, receipt["status"], receipt["answer"])
    if core.measured(card, row["responses"]) != row["scores"]:
        raise ValueError("stored score differs from the bound grader response")
    counts.update(cells=1, both_grades_present=int(all(score is not None for score in row["scores"].values())))
    counts["actor_unavailable"] += int(actor_status != "OK")


def audit(include_promotion=False):
    plan = core.READ(OLD_PRIVATE / "FROZEN.json")
    if core.READ(PRIVATE / "CACHE_RECOVERY.json")["original_plan_sha256"] != core.sha(plan):
        raise ValueError("corrected ledger differs from the frozen input plan")
    cards = {c["uid"]: c for name in ("train", "frontier") for c in plan["splits"][name]}
    reused = archive_catalog(plan["service"])
    report = {}
    for mode in core.MODES:
        current = current_receipts(RUN / mode, plan["service"])
        known = instructions(mode)
        counts = Counter()
        for path in sorted((PRIVATE / mode / "cells").glob("*/*.json")):
            row = core.READ(path)
            uid = row["uid"]
            if path.stem != core.sha(uid) or uid not in cards:
                raise ValueError("cell path is inconsistent or outside exposed search partitions")
            verify_cell(row, cards[uid], known[path.parent.name], reused, current, counts)
        report[mode] = dict(counts)
    if include_promotion:
        current = current_receipts(RUN / "PROMOTION", plan["service"])
        from promotion_readout import read as check_promotion_settlement
        check_promotion_settlement()
        selection = core.READ(PRIVATE / "PROMOTION_SELECTION.json")["instruction_sha256"]
        cases = {c["uid"]: c for c in plan["splits"]["promotion"]}
        arms = core.READ(PRIVATE / "PROMOTION" / "EVIDENCE.json")
        for mode, key in selection.items():
            counts = Counter()
            if key == core.SEED_HASH:
                if arms[mode] != arms["BASE"]:
                    raise ValueError("a native-writer winner must exactly reuse the seed arm")
                counts["seed_cells_reused"] = len(cases)
            else:
                instruction = instructions(mode)[key]
                for uid, row in arms[mode].items():
                    verify_cell(row, cases[uid], instruction, reused, current, counts)
            report[f"PROMOTION/{mode}"] = dict(counts)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-promotion", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(args.include_promotion), indent=2, sort_keys=True))
