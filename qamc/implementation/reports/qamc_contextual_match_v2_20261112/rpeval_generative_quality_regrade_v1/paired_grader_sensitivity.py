"""Replay the paired directions of the two settled Figure 14 graders."""

from collections import Counter
from contextlib import redirect_stdout
import json
from pathlib import Path
import re
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
TRIAL = run_path(str(HERE / "trial.py"))
READ = TRIAL["READ"]
FIGURE = TRIAL["FIGURE"]
ARMS = TRIAL["METHODS"]
METRICS = TRIAL["METRICS"]
ROLE_INTERVAL = run_path(str(HERE.parent / "integrated_fresh_rpeval_v1/role_bounds.py"))["interval"]


def sign(value):
    return "+" if value > 0 else "-" if value < 0 else "0"


def differences(cards, qwen, gpt):
    result = {}
    for arm in ARMS[1:]:
        metrics = {}
        for metric in METRICS:
            direction = 1 if metric in ("Micro", "Macro") else -1
            deltas = [[direction * (grades[uid]["QAMC"][metric] - grades[uid][arm][metric])
                       for uid in cards] for grades in (qwen, gpt)]
            sensitivity = {}
            for grader, values in zip(("Qwen", "GPT-4.1"), deltas, strict=True):
                total = sum(values)
                sensitivity[grader] = {"total": total, "omit_one_source": [total - max(values), total - min(values)]}
            counts = Counter(sign(a) + sign(b) for a, b in zip(*deltas, strict=True))
            metrics[metric] = dict(sensitivity, paired_direction=dict(sorted(counts.items())))
        result[arm] = metrics
    return result


def macro_joint(cards, qwen, gpt):
    strata = {"all_ignore": [], "any_applicable": []}
    for uid, card in cards.items():
        strata["all_ignore" if card["stratum"] == "all_A" else "any_applicable"].append(uid)
    result = {}
    for stratum, uids in strata.items():
        counts = {}
        for arm in ARMS:
            pairs = Counter((qwen[u][arm]["Macro"], gpt[u][arm]["Macro"]) for u in uids)
            counts[arm] = {"both": pairs[1, 1], "qwen_only": pairs[1, 0],
                           "gpt_only": pairs[0, 1], "neither": pairs[0, 0]}
        result[stratum] = {"tasks": len(uids), "counts": counts}
    return result


def mixed_role_bounds(cards, qwen, gpt):
    roles_by_task = {}
    for uid, card in cards.items():
        if card["stratum"] == "all_A":
            continue
        frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
        assert len(labels) == card["positions"] and set(labels) & {"B", "C"}
        roles_by_task[uid] = labels
    result = {}
    for grader, grades in (("Qwen", qwen), ("GPT-4.1", gpt)):
        result[grader] = {}
        for name, selected in (("ignore", "A"), ("applicable", "BC")):
            counts = {uid: sum(label in selected for label in labels) for uid, labels in roles_by_task.items()}
            arms = {}
            for arm in ARMS:
                intervals = {uid: ROLE_INTERVAL(grades[uid][arm]["Micro"], count, len(roles_by_task[uid]))
                             for uid, count in counts.items()}
                arms[arm] = {
                    "matches": [sum(lo for lo, _ in intervals.values()), sum(hi for _, hi in intervals.values())],
                    "tasks_requiring_a_mismatch": sum(hi < counts[uid] for uid, (_, hi) in intervals.items()),
                }
            result[grader][name] = {"positions": sum(counts.values()), "arms": arms}
    return {"tasks": len(roles_by_task), "by_grader": result}


def reconstruct(research):
    cards, original, answers = TRIAL["AUDIT"]["fresh_grades"](research)
    cards = {uid: card for uid, card in cards.items() if all((uid, arm) in answers for arm in ARMS)}
    assert len(cards) == len({c["group"] for c in cards.values()}) == 34
    assert sum(c["positions"] for c in cards.values()) == 170
    root = research / "runs" / HERE.parent.name
    private = root / HERE.name / "private"
    pin = READ(private / "FROZEN.json")

    def jobs(model, needs_score):
        return [(uid, arm, TRIAL["wire_for"](card, FIGURE, answers[uid, arm], model))
                for uid, card in cards.items() for arm in ARMS if needs_score(uid, arm)]

    def receipts(stage, planned):
        with redirect_stdout(sys.stderr):
            archive, _ = TRIAL["score_stage"](root, private, pin, stage, FIGURE, cards, planned, False)
        return {key: TRIAL["validated"](receipt["doc"], FIGURE, cards[key[0]]["positions"])
                for key, receipt in archive.items()}

    gpt_receipts = receipts("GPTFigure14", jobs(TRIAL["GPT"], lambda *_: True))
    gpt = {uid: {arm: gpt_receipts[uid, arm] for arm in ARMS} for uid in cards}
    qwen = {uid: {arm: dict(original[FIGURE][uid][arm]) for arm in ARMS} for uid in cards}
    missing = jobs(TRIAL["QWEN"], lambda uid, arm: qwen[uid][arm]["Judge"] is None)
    qwen_exact = receipts("QwenFigure14", missing)
    repairs = [(uid, arm, TRIAL["clarify"](wire)) for uid, arm, wire in missing
               if qwen_exact[uid, arm]["Judge"] is None]
    qwen_repaired = receipts("QwenFigure14Format", repairs)
    for uid, arm, _ in missing:
        key = uid, arm
        completed = qwen_repaired[key] if key in qwen_repaired else qwen_exact[key]
        qwen[uid][arm]["Judge"] = completed["Judge"]

    assert all(grade[a][f] is not None for collection in (qwen, gpt)
               for grade in collection.values() for a in ARMS for f in METRICS)
    aggregate = TRIAL["summarize_cross"](cards, qwen, gpt)
    assert aggregate == READ(HERE / "RESULTS.json")["crossover"]
    return cards, answers, qwen, gpt


def replay(research):
    cards, _, qwen, gpt = reconstruct(research)
    return {"source_groups": len(cards), "preference_positions": sum(c["positions"] for c in cards.values()),
            "new_model_calls": 0, "contrasts": differences(cards, qwen, gpt),
            "macro_joint": macro_joint(cards, qwen, gpt),
            "mixed_role_bounds": mixed_role_bounds(cards, qwen, gpt)}


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
