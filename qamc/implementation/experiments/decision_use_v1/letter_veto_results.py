"""Reconstruct selections, outcomes and the paired comparison without a model."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import letter_necessity_results as parent
from confirmation_results import require
from recipient_choice import CONDITIONS, resolve
from support_results import load

LOCK = "61f306cea825c45c89373c5651fb24d431c43c9c8b7d9c07b0e1b29a4cf55331"
ROSTER = "e360f2309b8b673b34f73de41ccc70e17e40a8904d5950e04946fc6de26ccab9"
ARMS = ("incumbent","short") + CONDITIONS


def validate(data):
    require(data["version"] == LOCK and data["roster"] == ROSTER, "Study changed")
    pilot = load("necessity_pilot")
    rows = parent.validate(pilot)
    require(data["rows"].keys() == pilot["rows"].keys(), "Missing pairs")
    for r in rows:
        key = f'{r["i"]:03d}-QAMC-{r["draw"]}'
        item = data["rows"][key]
        ref = pilot["rows"][key]
        require(item["tag"] == ref["tag"] and item["original_input"] == ref["original_input"]
                and item["answers"]["short"] == ref["scores"]["short"]["answer"]
                and re.fullmatch("[0-9a-f]{64}", item["answers"]["incumbent"]),
                "Unmatched proposals")
        require(set(item["votes"]) == set(item["selected"]) == set(CONDITIONS),
                "Missing comparison")
        r["votes"] = item["votes"]
        r["selected"] = {}
        for arm in CONDITIONS:
            votes = item["votes"][arm]
            require(isinstance(votes, list), "Votes out of order")
            picked = resolve(votes)
            require(picked == item["selected"][arm], "Invalid choice")
            r["selected"][arm] = picked
            r["results"][arm] = r["results"][picked]
    return rows


def table(rows):
    scores = {}
    for arm in ARMS:
        values = [r["results"][arm] for r in rows]
        entry = parent.panel.describe(values, "outcome")
        for k in ("brief","emphasis","tone"):
            entry[k] = sum(x[k] or 0 for x in values)
        if arm in CONDITIONS:
            entry["shortened"] = sum(r["selected"][arm] == "short" for r in rows)
            entry["invalid_votes"] = sum(r["votes"][arm].count("invalid") for r in rows)
        scores[arm] = entry
    pairs = [(a,b) for a in CONDITIONS for b in ("incumbent","short")] + [("task","style")]
    comparisons = {a+"_vs_"+b:parent.difference(rows,a,b) for a,b in pairs}
    ceiling = sum(max(r["results"][a]["outcome"][0] for a in ARMS[:2]) for r in rows)
    changed = sum(r["selected"]["task"] != r["selected"]["style"] for r in rows)
    return dict(scores=scores, paired=comparisons, different_choices=changed, either_passes=ceiling)


def qualifies(stats):
    s = stats["scores"]
    task, old = s["task"], s["incumbent"]
    return (task["passed"] > s["style"]["passed"] and task["passed"] >= old["passed"] + 2
            and stats["paired"]["task_vs_incumbent"]["losses"] <= 1
            and task["full"] >= old["full"] - 1 and task["misused"] <= old["misused"])


def report(data):
    rows = validate(data)
    result = table(rows)
    result["advance"] = qualifies(result)
    result["profiles"] = {str(k):table([r for r in rows if r["profile"] == k]) for k in (1,7)}
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    options = p.parse_args()
    results = report(load("letter_veto"))
    if options.write:
        (HERE/"letter_veto_stats.json").write_text(json.dumps(results,indent=1)+"\n",
                                                    encoding="utf8",newline="\n")
    else:
        require(results == load("letter_veto_stats"), "Selection results changed")
    for name, row in results["scores"].items():
        print(name, row)
    print(results["paired"], "advance", results["advance"])
