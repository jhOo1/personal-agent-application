"""Compare settled search cells with their exact seed. Never read promotion outcomes."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json

from aggregate import PRIVATE, read


def direction(delta):
    return "gain" if delta > 0 else "loss" if delta < 0 else "tie"


def rpe_delta(base, candidate):
    detailed_before, detailed_after = (row["scores"]["DetailedJudge"] for row in (base, candidate))
    figure_before, figure_after = (row["scores"]["Figure14Judge"] for row in (base, candidate))
    return {
        "positions": detailed_before["match"]["positions"],
        "detailed_delta": detailed_after["match"]["matched"] - detailed_before["match"]["matched"],
        "figure14_delta": figure_after["matched"] - figure_before["matched"],
        **{field + "_delta": detailed_after[field] - detailed_before[field] for field in ("OPB", "UPB", "FM")},
    }


def persist_delta(base, candidate, track):
    field = "failure_strict_utility" if track == "beneficial_memory_usage" else "failure_release"
    return {judge + "_pass_delta": int(base["scores"][judge][field]) - int(candidate["scores"][judge][field])
            for judge in ("GPT", "Qwen")}


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def cell(path):
    row = read(path)
    if path.stem != sha256(row["uid"].encode()).hexdigest():
        raise ValueError("The cell does not match its frozen root")
    return row


def audit(split, corrected=False, candidate=None):
    if split not in ("train", "frontier"):
        raise ValueError("audit only supports exposed search partitions")
    frozen = read(PRIVATE / "FROZEN.json")
    activity = PRIVATE
    if corrected:
        activity = PRIVATE.parent.with_name("native_contract_evolution_v2") / "private"
        if read(activity / "CACHE_RECOVERY.json")["original_plan_sha256"] != digest(frozen):
            raise ValueError("The corrected receipt ledger has a different source plan")
    cards = {card["uid"]: card for card in frozen["splits"][split]}
    baseline = {row["uid"]: row for path in (activity / "BASE" / "cells").glob("*/*.json")
                for row in [cell(path)] if row["uid"] in cards}
    totals = defaultdict(Counter)
    candidates = set()
    for mode in ("TRACE", "SCORE"):
        for path in sorted((activity / mode / "cells").glob("*/*.json")):
            instruction = path.parent.name
            if candidate and not instruction.startswith(candidate):
                continue
            candidates.add(instruction)
            row = cell(path)
            if row["uid"] not in cards:
                continue
            card = cards[row["uid"]]
            base = baseline[row["uid"]]
            domain, stratum = card["domain"], card["stratum"]
            tally = totals[mode, instruction[:12], domain, stratum]
            tally.update(settled=1)
            if any(score is None for variant in (row, base) for score in variant["scores"].values()):
                tally.update(missing_pair=1)
                continue
            tally.update(paired=1)
            if base["answer"] == row["answer"]:
                tally.update(exact_answer_reused=1)
            if domain == "RPEval":
                delta = rpe_delta(base, row)
                dirs = direction(delta["detailed_delta"]), direction(delta["figure14_delta"])
                tradeoff = delta["OPB_delta"] < 0 and delta["UPB_delta"] > 0
                tally.update(OPB_down_UPB_up=int(tradeoff))
            else:
                delta = persist_delta(base, row, stratum)
                dirs = direction(delta["GPT_pass_delta"]), direction(delta["Qwen_pass_delta"])
            tally.update(delta)
            tally.update({"paired_" + "_".join(dirs): 1})
    if candidate and len(candidates) != 1:
        raise ValueError("Pass a unique prefix of a saved instruction hash")
    return {"/".join(k): dict(v) for k, v in sorted(totals.items())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("train", "frontier"), default="train")
    parser.add_argument("--corrected", action="store_true")
    parser.add_argument("--candidate", help="Inspect one instruction by its unique hash prefix")
    options = parser.parse_args()
    print(json.dumps(audit(options.split, options.corrected, options.candidate), sort_keys=True, indent=2))
