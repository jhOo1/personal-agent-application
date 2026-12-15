"""Recompute preference selection, fixed-answer checks and downstream comparisons offline."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from confirmation_results import require
from support_results import load
import independent_results
import intent_grading_results
import intent_results
import length_probe
import matched_calls
import perspective_results
import proposal_results
import recipient_results
import reversal_results
import within_question
import unified_grading_results
import unified_roles
import unified_results
import comparators
import voice_results


def check(name, analyze):
    result = analyze(load(name))
    require(result == load(name + "_stats"), "Analysis mismatch for " + name)
    print("Verified", name, flush=True)
    return result


def advice():
    stats = check("intent", lambda data: intent_results.report(data, load("intent_meta")))
    lengths = load("length_probe")
    meta = lengths["release"]
    expected = dict(release=meta, outcomes=length_probe.archived(meta),
                    aux=length_probe.auxiliary(load("intent")))
    require(lengths == expected, "Length allocation mismatch")
    print("Verified length controls")
    fixed = check("intent_grading", intent_grading_results.report)
    judges = list(load("intent_grading")["judges"].values())
    qwen = {r["label"]:r["scores"] for r in load("intent")["rows"] if r["groups"]["strict"]}
    require(fixed["qwen3.8-flash-next"]["delta"]["v41"]["net"] == stats["paired"]["v41"]["net"],
            "Fixed-answer change differs from original trial")
    shared = sum(all(d[key]["strict"]["Macro"] > d[key]["v41"]["Macro"]
                     for d in [qwen, *judges]) for key in qwen)
    require(shared == 7, "Different cases with unanimous improvements")
    print("All three judges saw gains on", shared, "of", len(qwen), "affected cases")


def letter(name, analyze):
    pilot = check(name + "_pilot", analyze)
    require(pilot["panel"] == "pilot", "Unexpected pilot data")
    if pilot["advance"]:
        extension = check(name + "_extension", analyze)
        require(extension["panel"] == "extension", "Repeated pilot")
    else:
        for suffix in ("", "_stats"):
            path = HERE / (name + "_extension" + suffix + ".json")
            require(not path.exists(), "Expanded an unsuccessful pilot")


def verify():
    advice()
    require(within_question.report() == load("within_question"), "Question allocation drift")
    check("matched_calls", matched_calls.report)
    check("reversal", reversal_results.report)
    letter("recipient", recipient_results.report)
    letter("perspective", perspective_results.report)
    for panel in ("pilot", "extension", "rounds"):
        if not check("voice_" + panel, voice_results.report)["advance"]:
            break
    check("independent", independent_results.report)
    check("unified", unified_results.report)
    check("unified_grading", unified_grading_results.report)
    unified_roles.verify(load("unified_roles"))
    check("proposal", proposal_results.report)
    require(comparators.report() == load("comparator_stats"), "External comparison drift")
    print("Verified archived comparators")


if __name__ == "__main__":
    verify()
