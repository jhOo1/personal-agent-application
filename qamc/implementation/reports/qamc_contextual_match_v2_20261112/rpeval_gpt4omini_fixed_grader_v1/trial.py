"""Grade existing RPEval answers with GPT-4o-mini on immutable Figure 14 wires."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "rpeval_generative_quality_regrade_v1"
PAIRED = run_path(str(PARENT / "paired_grader_sensitivity.py"))
TRIAL = PAIRED["TRIAL"]
READ = TRIAL["READ"]
ARMS = TRIAL["METHODS"]
METRICS = TRIAL["METRICS"]
FIGURE = TRIAL["FIGURE"]
MODEL = "gpt-4o-mini"
STAGE = "MiniFigure14"
SHA = TRIAL["sha"]


def cross(cards, judgments):
    result = {}
    for metric in METRICS:
        shared = [uid for uid in cards
                  if all(grades[uid][arm][metric] is not None for grades in judgments.values() for arm in ARMS)]
        denominator = sum(cards[uid]["positions"] for uid in shared) if metric == "Micro" else len(shared)
        result[metric] = {"tasks": len(shared), "denominator": denominator, "totals": {
            name: {arm: sum(grades[uid][arm][metric] for uid in shared) for arm in ARMS}
            for name, grades in judgments.items()}}
    return result


def macro_agreement(cards, qwen, gpt, mini):
    result = {}
    for stratum, ignore in (("all_ignore", True), ("any_applicable", False)):
        uids = [uid for uid, card in cards.items() if (card["stratum"] == "all_A") == ignore]
        by_method = {}
        for arm in ARMS:
            tuples = [(qwen[uid][arm]["Macro"], gpt[uid][arm]["Macro"], mini[uid][arm]["Macro"]) for uid in uids]
            counts = Counter("".join("?" if value is None else str(value) for value in verdicts)
                             for verdicts in tuples)
            nested = {"all_three_pass": counts["111"], "all_three_pass_upper": counts["111"] + counts["11?"],
                      "third_judge_pass": sum(verdicts[2] == 1 for verdicts in tuples),
                      "third_judge_missing": sum(verdicts[2] is None for verdicts in tuples),
                      "patterns_in_qwen_gpt_mini_order": dict(sorted(counts.items()))}
            by_method[arm] = nested
        result[stratum] = {"tasks": len(uids), "methods": by_method}
    return result


def main(research, action):
    cards, answers, qwen, gpt = PAIRED["reconstruct"](research)
    root = research / "runs" / HERE.parent.name
    previous = root / PARENT.name / "private"
    private = root / HERE.name / "private"
    reference = READ(previous / "FROZEN.json")["service"]
    old = READ(previous / "GPTFigure14_manifest.json")["units"]
    known = {(row["unit"]["root_id"], row["unit"]["method"]): row["request"] for row in old}
    jobs = []
    for uid, card in cards.items():
        for arm in ARMS:
            wire = TRIAL["wire_for"](card, FIGURE, answers[uid, arm], MODEL)
            assert dict(wire, model=TRIAL["GPT"]) == known[uid, arm]
            jobs.append((uid, arm, wire))
    assert len(jobs) == len(known) == 136
    pin = {"service": reference, "previous_registration": SHA(READ(previous / "FROZEN.json")),
           "allocation_sha256": SHA(jobs), "protocol_sha256": SHA((HERE / "PROTOCOL.md").read_bytes()),
           "code_sha256": SHA(Path(__file__).read_bytes()), "model": MODEL, "scoring_only": True}
    os.umask(0o077)
    private.mkdir(parents=True, exist_ok=True)
    with TRIAL["lock"](private / "runner.lock"):
        TRIAL["freeze"](private / "FROZEN.json", pin)
        if action == "prepare":
            print("Frozen exact-wire slots: 136. No model requests sent.")
            return
        execute = action == "run"
        first, raw_ledger = TRIAL["score_stage"](root, private, pin, STAGE, FIGURE, cards, jobs, execute)
        grades = {key: TRIAL["validated"](receipt["doc"], FIGURE, cards[key[0]]["positions"])
                  for key, receipt in first.items()}
        format_jobs = [(uid, arm, TRIAL["clarify"](wire)) for uid, arm, wire in jobs
                       if first[uid, arm]["status"] == "OK"
                       and any(value is None for value in grades[uid, arm].values())]
        format_receipts, format_ledger = TRIAL["score_stage"](
            root, private, pin, STAGE + "Format", FIGURE, cards, format_jobs, execute)
        supplements = {key: TRIAL["validated"](receipt["doc"], FIGURE, cards[key[0]]["positions"])
                       for key, receipt in format_receipts.items()}
        exact = {uid: {arm: grades[uid, arm] for arm in ARMS} for uid in cards}
        completed = {uid: {arm: {
            metric: grades[uid, arm][metric] if grades[uid, arm][metric] is not None
            else supplements.get((uid, arm), {}).get(metric) for metric in METRICS
        } for arm in ARMS} for uid in cards}
        preflight = list((private / "SyntheticPreflight" / "visible").glob("*/record.json"))
        assert len(preflight) == 1 and READ(preflight[0])["returned_models"] == [MODEL]
        result = {"assigned_tasks": len(cards), "assigned_positions": sum(c["positions"] for c in cards.values()),
                  "scoring_slots": len(jobs), "writer_calls": 0, "model": MODEL,
                  "synthetic_preflight": {"status": READ(preflight[0])["status"], "usage": READ(preflight[0])["usage"]},
                  "ledger": {"exact_wire": raw_ledger, "format_completion": format_ledger}, "views": {}}
        for name, grades_view in (("exact_wire", exact), ("format_completed", completed)):
            methods = {"Qwen": qwen, "GPT-4.1": gpt, "GPT-4o-mini": grades_view}
            result["views"][name] = {"mini_figure14": TRIAL["compare"](cards, grades_view),
                                     "three_grader_common": cross(cards, methods),
                                     "macro_agreement": macro_agreement(cards, qwen, gpt, grades_view)}
        TRIAL["freeze"](private / "SETTLED_AGGREGATE.json", result)
        print(json.dumps(result, indent=2, sort_keys=True), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("prepare", "run", "replay"))
    args = parser.parse_args()
    main(args.research.resolve(), args.action)
