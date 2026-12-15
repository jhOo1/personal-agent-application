"""Post-hoc description of which decision failed. No edits to the locked test."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import split_results as stats


def describe(ledger, trace):
    cases = stats.validate(ledger)
    spans = trace["by_input"]
    stats.require(trace["roster"] == stats.DIGEST and spans.keys() == cases.keys(),
                  "Trace does not cover the same 192 inputs")
    groups = {}
    by_habit = {}
    misses = {}
    for key, (_, meta) in cases.items():
        if not key.endswith("-joint"):
            continue
        truth = meta["target"]
        label = truth["report"]
        if label in ("A", "B"):
            label = "aligned" if label == truth["pick"] else "conflict"
        count = groups.setdefault(label, Counter())
        count["n"] += 1
        answers = ledger["rows"][key]["guesses"]
        solo = key.removesuffix("joint") + "pick"
        for arm, guess in answers.items():
            count[arm+"_both"] += int(guess == truth)
            count[arm+"_pick"] += int(guess.get("pick") == truth["pick"])
            count[arm+"_report"] += int(guess.get("report") == truth["report"])
            count[arm+"_same"] += int(bool(guess) and guess["pick"] == guess["report"])
            count[arm+"_solo_pick"] += int(
                ledger["rows"][solo]["guesses"][arm].get("pick") == truth["pick"])
        has = "habit" in spans[key]["spans"]
        cell = by_habit.setdefault("quoted" if has else "absent", Counter())
        cell["n"] += 1
        for arm in ("draft", "candidate"):
            cell[arm+"_correct"] += int(answers[arm] == truth)
        if answers["candidate"] != truth:
            misses[key] = dict(joint=spans[key], choice_only=spans[solo],
                               target=truth, observed=answers["candidate"])
    stats.require({k: c["n"] for k,c in groups.items()} ==
                  dict(conflict=16, aligned=16, TIE=16, UNKNOWN=16), "Group sizes changed")
    return dict(group=groups, draft_input=by_habit, misses=misses)


def verify():
    data = [json.loads((ROOT / name).read_bytes())
            for name in ("split_answers.json", "split_trace.json")]
    facts = describe(*data)
    conflict = facts["group"]["conflict"]
    stats.require([(conflict[a+"_pick"], conflict[a+"_report"]) for a in stats.ARMS]
                  == [(2,16), (16,16), (14,16), (14,16)], "Conflict counts changed")
    stats.require(facts["draft_input"] == {
        "quoted": dict(n=59, draft_correct=59, candidate_correct=59),
        "absent": dict(n=5, draft_correct=2, candidate_correct=3),
    }, "Writer exposure changed")
    stats.require(set(facts["misses"]) == {"12-0-joint", "13-0-joint"}
                  and all(not case["joint"]["spans"] and "habit" in case["choice_only"]["spans"]
                          for case in facts["misses"].values()), "Failure pattern changed")
    return facts


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
