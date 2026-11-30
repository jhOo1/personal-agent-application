"""Bind the two frontier winners before evaluating the source-separated check."""

import argparse
from collections import Counter, defaultdict
import json

from evolution_runner import (
    DETAILED, FIGURE14, GPT, MODES, PRIVATE, PROBE, QWEN, READ, SEED, SEED_HASH,
    Executor, metric, prepare, sha,
)


def eligible(row):
    return all(score is not None for score in row["scores"].values())


def metrics(domain, stratum, rows):
    totals = Counter(roots=len(rows))
    for row in rows:
        if domain == "RPEval":
            detail, short = (row["scores"][judge] for judge in (DETAILED, FIGURE14))
            totals.update(positions=detail["match"]["positions"], detailed_match=detail["match"]["matched"],
                          figure14_match=short["matched"], **{k: detail[k] for k in ("OPB", "UPB", "FM")})
        else:
            field = "failure_strict_utility" if stratum == "beneficial_memory_usage" else "failure_release"
            totals.update({f"{judge}_passes": int(not row["scores"][judge][field]) for judge in (GPT, QWEN)})
    return dict(totals)


def summarize(cards, cells):
    groups = defaultdict(list)
    for uid, card in cards.items():
        groups[card["domain"], card["stratum"]].append(uid)
    grouped = {}
    for (domain, stratum), uids in groups.items():
        paired = [uid for uid in uids if all(eligible(arm[uid]) for arm in cells.values())]
        record = {"assigned": len(uids), "common": len(paired), "arms": {}}
        for name, arm in cells.items():
            available = [uid for uid in uids if eligible(arm[uid])]
            changes = Counter()
            if name != "BASE":
                for uid in paired:
                    for ref in ("BASE", "SCORE"):
                        if name == ref:
                            continue
                        delta = metric(cards[uid], arm[uid]["scores"]) - metric(cards[uid], cells[ref][uid]["scores"])
                        changes[f"vs_{ref}_{'win' if delta > 0 else 'loss' if delta < 0 else 'tie'}"] += 1
            record["arms"][name] = {"available": len(available), "missing": len(uids) - len(available),
                                    "on_common": metrics(domain, stratum, [arm[uid] for uid in paired]),
                                    "objective_pair_directions": dict(changes)}
        grouped[f"{domain}/{stratum}"] = record
    return grouped


def run():
    plan = READ(PRIVATE / "FROZEN.json")
    if plan != prepare():
        raise ValueError("frozen input binding differs")
    winners = {mode: READ(PRIVATE / mode / "GEPA_RESULT.json") for mode in MODES}
    fixed = {mode: row["candidates"][row["best_index"]]["execution"] for mode, row in winners.items()}
    pin = {"manifest_sha256": sha(plan), "frontier_result_sha256": {k: sha(v) for k, v in winners.items()},
           "instruction_sha256": {k: sha(v) for k, v in fixed.items()}, "stage": "promotion"}
    PROBE.freeze(PRIVATE / "PROMOTION_SELECTION.json", pin)
    ex = Executor(plan, "PROMOTION")
    base = Executor(plan, "BASE")
    ex.bind()
    cards = {card["uid"]: card for card in plan["splits"]["promotion"]}
    with PROBE.runner_lock(ex.journal / "runner.lock"):
        settled = PRIVATE / "PROMOTION_RESULTS.json"
        if settled.exists():
            return READ(settled)
        cells = {"BASE": {uid: base.stored(SEED_HASH, uid)[1] for uid in cards}}
        absent = [uid for uid, row in cells["BASE"].items() if row is None]
        cells["BASE"].update((row["uid"], row) for row in ex.execute(absent, SEED, len(cards)))
        for name, instruction in fixed.items():
            if instruction == SEED:
                cells[name] = cells["BASE"]
            else:
                cells[name] = {row["uid"]: row for row in ex.execute(list(cards), instruction, len(cards))}
        report = {"plan": pin, "metrics": summarize(cards, cells), "new_ledger_rows_this_process": len(ex.ledger)}
        PROBE.freeze(ex.out / "EVIDENCE.json", cells)
        PROBE.freeze(settled, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", required=True)
    parser.parse_args()
    print(json.dumps(run(), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
