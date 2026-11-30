"""Compare settled search cells with their exact seed. Never read promotion outcomes."""

import argparse
from collections import Counter, defaultdict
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


def audit(split):
    if split not in ("train", "frontier"):
        raise ValueError("audit only supports exposed search partitions")
    frozen = read(PRIVATE / "FROZEN.json")
    cards = {card["uid"]: card for card in frozen["splits"][split]}
    baseline = {row["uid"]: row for path in (PRIVATE / "BASE" / "cells").glob("*/*.json")
                for row in [read(path)] if row["uid"] in cards}
    totals = defaultdict(Counter)
    for mode in ("TRACE", "SCORE"):
        for path in sorted((PRIVATE / mode / "cells").glob("*/*.json")):
            row = read(path)
            if row["uid"] not in cards:
                continue
            card = cards[row["uid"]]
            base = baseline[row["uid"]]
            domain, stratum = card["domain"], card["stratum"]
            cell = totals[mode, path.parent.name[:12], domain, stratum]
            cell.update(settled=1)
            if any(score is None for variant in (row, base) for score in variant["scores"].values()):
                cell.update(missing_pair=1)
                continue
            cell.update(paired=1)
            if base["answer"] == row["answer"]:
                cell.update(exact_answer_reused=1)
            if domain == "RPEval":
                delta = rpe_delta(base, row)
                dirs = direction(delta["detailed_delta"]), direction(delta["figure14_delta"])
                tradeoff = delta["OPB_delta"] < 0 and delta["UPB_delta"] > 0
                cell.update(OPB_down_UPB_up=int(tradeoff))
            else:
                delta = persist_delta(base, row, stratum)
                dirs = direction(delta["GPT_pass_delta"]), direction(delta["Qwen_pass_delta"])
            cell.update(delta)
            cell.update({"paired_" + "_".join(dirs): 1})
    return {"/".join(k): dict(v) for k, v in sorted(totals.items())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("train", "frontier"), default="train")
    print(json.dumps(audit(parser.parse_args().split), sort_keys=True, indent=2))
