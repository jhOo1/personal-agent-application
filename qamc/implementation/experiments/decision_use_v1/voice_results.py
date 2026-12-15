"""Assess neutral wording and content without reopening any original rating."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require
from support_results import load
import perspective_results as prior
import letter_panel_results as letters

LOCK = "62e5658f2a6cd0c68c60bde211cb8ea6c6099075d3cfbb63a098a575e213cc3e"


def report(data):
    panel = data["panel"]
    require(panel in ("pilot", "extension", "rounds") and data["version"] == LOCK, "Changed study")
    original = load("perspective_history")
    groups = prior.history(original)
    pilot = set(load("perspective_pilot")["rows"])
    keys = {r["key"] for r in groups if
            ("rounds" if r["draw"] > 1 else "pilot" if r["key"] in pilot else "extension") == panel}
    require(set(data["rows"]) == keys, "Missing assignment or draw")
    general = load("perspective_" + panel)["rows"] if panel != "rounds" else None
    if general is not None:
        require(set(general) == keys, "Competing edit is unmatched")
    graded, baseline, outcomes = [], [], Counter()
    for r in groups:
        k = r["key"]
        if k not in keys:
            continue
        receipt = data["rows"][k]
        outcome = receipt["outcome"]
        outcomes[outcome] += 1
        require(outcome in ("changed", "keep", "invalid", "withheld") and
                all(type(receipt[n]) is int and receipt[n] >= 0 for n in ("edits", "rejected")),
                "Unknown action")
        result = receipt["result"]
        if outcome != "changed":
            require(result == original[k]["original"], "Repeated original scored differently")
        else:
            require(receipt["edits"] > 0, "Empty edit changed answer")
        r["limited"] = prior.decode(result, r["profile"])
        if general is not None:
            r["general"] = prior.decode(general[k]["general"], r["profile"])
        graded.append(r)
        baseline.append(dict(task=r["assignment"], original=original[k]["original"]["grades"],
                             final=result["grades"]))
    arms = ["original", "limited"] + ([] if general is None else ["general"])
    totals = prior.totals(graded, arms)
    by_profile = {str(p): prior.totals([r for r in graded if r["profile"] == p], arms)
                  for p in (3, 6)}
    original, limited = totals["original"], totals["limited"]
    if general is None:
        effects = {"original": letters.paired(baseline)}
    else:
        effects = {arm: prior.paired(graded, "limited", arm, "joint") for arm in ("original", "general")}
    passes = (limited["joint"] >= original["joint"] + 2 if panel == "pilot" else
              effects["original"]["ci_pp"][0] > 0)
    return dict(panel=panel, n=len(keys), outcomes=dict(outcomes), totals=totals, by_profile=by_profile,
                effects=effects, edits=sum(r["edits"] for r in data["rows"].values()),
                rejected=sum(r["rejected"] for r in data["rows"].values()),
                advance=(passes and limited["perspective"] > original["perspective"] and
                         limited["full"] >= original["full"] and limited["misuse"] <= original["misuse"]))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    summary = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(summary == json.loads(args.check.read_bytes()), "Changed decision")
    print(summary["panel"], summary["outcomes"], summary["totals"], summary["advance"])
