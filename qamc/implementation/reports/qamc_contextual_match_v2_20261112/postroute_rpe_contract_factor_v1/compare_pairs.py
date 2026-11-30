"""Compare saved matched endpoints without dispatch, with and without known score flags."""

import json

from compare_archive import reference_scores
from trial_contract import ARMS, PRIVATE, read


def compare(left, right, known_scope):
    counts = {"allocated": 0, "pairs": 0, "positions": 0, "left": 0, "right": 0,
              "wins": 0, "losses": 0, "ties": 0,
              "unflagged": {"pairs": 0, "positions": 0, "left": 0, "right": 0}}
    for a, b in zip(left, right, strict=True):
        counts["allocated"] += 1
        x, y = ((r.get("score") or {}).get("match") for r in (a, b))
        if not x or not y:
            continue
        if x["positions"] != y["positions"]:
            raise ValueError("unequal same-case denominator")
        counts["pairs"] += 1
        counts["positions"] += x["positions"]
        counts["left"] += x["matched"]
        counts["right"] += y["matched"]
        delta = x["matched"] - y["matched"]
        counts["wins" if delta > 0 else "losses" if delta < 0 else "ties"] += 1
        if known_scope and a.get("score_flags") == b.get("score_flags") == []:
            counts["unflagged"]["pairs"] += 1
            counts["unflagged"]["positions"] += x["positions"]
            counts["unflagged"]["left"] += x["matched"]
            counts["unflagged"]["right"] += y["matched"]
    if not known_scope:
        counts["unflagged"] = None
    return counts


def results():
    plan = read(PRIVATE / "FROZEN.json")
    outcomes = read(PRIVATE / "RESULTS.json")
    cards = [r["card"] for r in plan["rows"]]
    scored = {(r["uid"], r["method"]): r for r in outcomes["rows"]}
    data = {arm: [scored[row["uid"], arm] for row in cards] for arm in ARMS}
    externals = ("RPR_PAPER_FULL", "DES2GEN_FULL", "MEMADAPTER_FULL")
    scores = reference_scores({"rows": cards})
    data.update({key: [{"score": scores.get((row["uid"], key))} for row in cards] for key in externals})
    data["ARCHIVED_IPE"] = [{"score": c["base_score"], "score_flags": c["base_flags"]} for c in cards]
    comparisons = (("ROUTED_FIGURE", "ROUTED_SHARED"), ("IPE_FIGURE", "IPE_SHARED"),
                   ("IPE_SHARED", "ROUTED_SHARED"), ("IPE_FIGURE", "ROUTED_FIGURE"),
                   *(("IPE_FIGURE", r) for r in ("ARCHIVED_IPE", *externals)))
    return {a + "_vs_" + b: compare(data[a], data[b], b not in externals) for a, b in comparisons}


if __name__ == "__main__":
    print(json.dumps(results(), sort_keys=True, indent=2))
