"""Verify settled promotion evidence and compare all methods on shared roots."""

from collections import Counter, defaultdict
import json

import evolution_runner as core
from matched_opponents import OPPONENTS, PERSIST_METHODS, RPE_METHODS, coverage
from recover_partition_cache import PRIVATE


def metric_values(card, row):
    scores = row["scores"]
    if card["domain"] == "RPEval":
        detail, short = (scores[judge] for judge in (core.DETAILED, core.FIGURE14))
        return {
            "detailed_match": (None if detail is None else detail["match"]["matched"], card["positions"]),
            "figure14_match": (None if short is None else short["matched"], card["positions"]),
            **{name: (None if detail is None else detail[name], 5) for name in ("OPB", "UPB", "FM")},
        }
    field = "failure_strict_utility" if card["stratum"] == "beneficial_memory_usage" else "failure_release"
    return {f"{name}_passes": (None if scores[name] is None else int(not scores[name][field]), 1)
            for name in (core.GPT, core.QWEN)}


def pair_summary(cards, candidate, reference):
    totals = defaultdict(Counter)
    for uid, card in cards.items():
        candidate_values = metric_values(card, candidate[uid])
        reference_values = metric_values(card, reference[uid])
        for name, (left, limit) in candidate_values.items():
            right, _ = reference_values[name]
            row = totals[name]
            row.update(assigned=1, allocated_units=limit, candidate_missing=int(left is None),
                       reference_missing=int(right is None))
            row["lower"] += (0 if left is None else left) - (limit if right is None else right)
            row["upper"] += (limit if left is None else left) - (0 if right is None else right)
            if left is None or right is None:
                continue
            row.update(common=1, common_units=limit, candidate=left, reference=right)
            # Direction expresses quality. The numerical bounds above are
            # always raw candidate minus reference, including error metrics.
            better = left < right if name in {"OPB", "UPB", "FM"} else left > right
            row["wins" if better else "ties" if left == right else "losses"] += 1
    return {name: dict(row) for name, row in totals.items()}


def common_summary(cards, arms):
    common = [uid for uid, card in cards.items()
              if all(all(value is not None for value, _ in metric_values(card, cells[uid]).values())
                     for cells in arms.values())]
    out = {}
    for arm, cells in arms.items():
        totals = Counter()
        for uid in common:
            totals.update({name: value for name, (value, _) in metric_values(cards[uid], cells[uid]).items()})
        out[arm] = dict(totals)
    return {"assigned_roots": len(cards), "common_roots": len(common), "scores": out,
            "common_match_positions": sum(cards[uid].get("positions", 0) or 0 for uid in common
                                          if cards[uid]["domain"] == "RPEval")}


def summarize(cards, arms):
    groups = defaultdict(dict)
    for uid, card in cards.items():
        for group in (card["domain"], f"{card['domain']}/{card['stratum']}"):
            groups[group][uid] = card
    report = {}
    for group, group_cards in sorted(groups.items()):
        opponents = RPE_METHODS if group.startswith("RPEval") else PERSIST_METHODS
        applicable = {arm: arms[arm] for arm in ("BASE", "TRACE", "SCORE", *opponents)}
        row = common_summary(group_cards, applicable)
        row["pairs"] = {f"{candidate}/{reference}": pair_summary(group_cards, applicable[candidate], applicable[reference])
                        for candidate in ("TRACE", "SCORE") for reference in ("BASE", *opponents)}
        row["pairs"]["TRACE/SCORE"] = pair_summary(group_cards, applicable["TRACE"], applicable["SCORE"])
        report[group] = row
    return report


def verify_arm(cards, cells):
    if set(cards) != set(cells):
        raise ValueError("the assigned roots differ from the settled evidence")
    for uid, card in cards.items():
        cell = cells[uid]
        if cell["uid"] != uid or set(cell["scores"]) != set(card["judges"]):
            raise ValueError("invalid evaluation root or scorer binding")
        if core.measured(card, cell["responses"]) != cell["scores"]:
            raise ValueError("settled grades do not match saved judge responses")
        if any(value is not None for value in cell["scores"].values()) and not cell["answer"]:
            raise ValueError("a score is missing its final answer")
        if any(value is not None and not 0 <= value <= limit
               for value, limit in metric_values(card, cell).values()):
            raise ValueError("a grade is outside its registered range")


def read():
    plan = core.READ(PRIVATE / "FROZEN.json")
    selection = core.READ(PRIVATE / "PROMOTION_SELECTION.json")
    if selection["manifest_sha256"] != core.sha(plan):
        raise ValueError("promotion selection does not match the source plan")
    for mode in ("TRACE", "SCORE"):
        settled = core.READ(PRIVATE / mode / "GEPA_RESULT.json")
        instruction = settled["candidates"][settled["best_index"]]["execution"]
        if (selection["frontier_result_sha256"][mode] != core.sha(settled)
                or selection["instruction_sha256"][mode] != core.sha(instruction)):
            raise ValueError("the locked instruction differs from the optimizer result")
    if core.READ(PRIVATE / "PROMOTION_RESULTS.json")["plan"] != selection:
        raise ValueError("promotion result does not match the locked assignment")
    cards = {card["uid"]: card for card in plan["splits"]["promotion"]}
    arms = core.READ(PRIVATE / "PROMOTION/EVIDENCE.json")
    if set(arms) != {"BASE", "TRACE", "SCORE"}:
        raise ValueError("the three registered promotion arms are required")
    for cells in arms.values():
        verify_arm(cards, cells)

    pin = core.READ(OPPONENTS / "FROZEN.json")
    settled = core.READ(OPPONENTS / "RESULTS.json")
    if pin["registered_source_plan"] != core.sha(plan) or settled["registration"] != coverage(pin):
        raise ValueError("opponent settlement does not match the registered sources")
    opponents = core.READ(OPPONENTS / "GRADED_CELLS.json")
    for domain, methods in (("RPEval", RPE_METHODS), ("PersistBench", PERSIST_METHODS)):
        assigned = {uid: card for uid, card in cards.items() if card["domain"] == domain}
        for method in methods:
            cells = opponents[method]
            verify_arm(assigned, cells)
            hashes = {row["root"]: row["answer_sha256"] for row in pin["methods"] if row["opponent"] == method}
            if {uid: core.sha(cell["answer"]) if cell["answer"] else None for uid, cell in cells.items()} != hashes:
                raise ValueError("an opponent answer differs from its frozen reference")

    return {"panel": "exposed source-disjoint development promotion",
            "promotion_source_sha256": core.sha(plan), "promotion_selection_sha256": core.sha(selection),
            "opponents_registration_sha256": core.sha(pin), "new_requests": 0,
            "groups": summarize(cards, arms | opponents)}


if __name__ == "__main__":
    if not (OPPONENTS / "RESULTS.json").is_file():
        raise SystemExit("Promotion and matched opponents have not settled.")
    print(json.dumps(read(), ensure_ascii=False, sort_keys=True, indent=2))
