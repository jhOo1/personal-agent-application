"""Summarize reversed-order decisions without resolving differences post hoc."""
from collections import Counter
import json
import sys


ARMS = ("QAMC", "RP")
VIEWS = ("TaskGPT", "TaskQwen", "HistoryGPT")


def compute(rows):
    winners = Counter()
    complete = Counter()
    pass_pairs = Counter()
    statuses = Counter()
    quotes = 0
    for row in rows:
        first, second = row["orders"]
        statuses.update((first["review"], second["review"]))
        quotes += first.get("quotes", 0) + second.get("quotes", 0)
        if first["review"] != "OK" or second["review"] != "OK":
            winners["missing_review"] += 1
            continue
        if first["winner"] == second["winner"]:
            winners[first["winner"]] += 1
        else:
            winners["order_disagreement"] += 1
        decisions = {}
        for arm in ARMS:
            votes = [cell["statuses"][arm] == "PASS" for cell in (first, second)]
            if votes[0] == votes[1]:
                decisions[arm] = votes[0]
                complete[arm] += int(votes[0])
                complete[f"{arm}_known"] += 1
        if len(decisions) == 2:
            pass_pairs["known"] += 1
            pass_pairs["same"] += int(decisions["QAMC"] == decisions["RP"])
            for arm in ARMS:
                pass_pairs[arm] += int(decisions[arm])
    difference = winners["QAMC"] - winners["RP"]
    unresolved = winners["missing_review"] + winners["order_disagreement"]
    return {"assigned": len(rows), "pair_preference": dict(winners),
            "net_all_assigned_bounds": [difference - unresolved, difference + unresolved],
            "complete_by_arm": dict(complete), "complete_on_common_pairs": dict(pass_pairs),
            "review_status": dict(statuses), "exact_answer_quotes": quotes}


def summarize(result):
    assert tuple(result["rows"]) == VIEWS
    full = {}
    for tag in VIEWS:
        rows = result["rows"][tag]
        assert len(rows) == 35
        counts = compute(rows)
        strata = sorted({row["stratum"] for row in rows})
        full[tag] = counts | {"by_stratum": {
            stratum: compute([row for row in rows if row["stratum"] == stratum])
            for stratum in strata
        }}
    task_win = all(full[tag]["net_all_assigned_bounds"][0] > 0 for tag in VIEWS[:2])
    history = full["HistoryGPT"]["pair_preference"]
    consistent_history = history.get("QAMC", 0) + history.get("RP", 0) + history.get("TIE", 0)
    gate = task_win and consistent_history > 0 and history.get("QAMC", 0) >= history.get("RP", 0)
    return {"views": full, "supports_task_delivery_advantage": gate,
            **{key: result[key] for key in ("requests", "status", "reported_tokens", "unknown_usage")}}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as source:
        print(json.dumps(summarize(json.load(source)), indent=2))
