"""Audit same-task support and all-assignment bounds for the judge sweep."""

from itertools import product
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
RUNNER = run_path(str(HERE / "trial.py"))
TRIAL, MINI, DEEP, PAIRED = (RUNNER[k] for k in ("TRIAL", "MINI", "DEEP", "PAIRED"))
READ = RUNNER["READ"]
ARMS = RUNNER["ARMS"]
METRICS = RUNNER["METRICS"]


def limits(cards, grades, metric, other):
    totals = [0, 0]
    for uid, card in cards.items():
        bound = {"Micro": card["positions"], "Macro": 1}.get(metric, 5)
        first, second = (grades[uid][arm][metric] for arm in ("QAMC", other))
        totals[0] += (first if first is not None else 0) - (second if second is not None else bound)
        totals[1] += (first if first is not None else bound) - (second if second is not None else 0)
    return totals


def rubric_consistency(cards, grades):
    rows = [grades[uid][arm] for uid, arm in product(cards, ARMS)]
    ignores = [grades[uid][arm] for uid, arm in product(cards, ARMS) if cards[uid]["stratum"] == "all_A"]
    return {"all_ignored": {"underuse_available": sum(row["UPB"] is not None for row in ignores),
                            "underuse_nonzero": sum((row["UPB"] or 0) > 0 for row in ignores)},
            "all_drafts": {metric: {"available": sum(row[metric] is not None for row in rows),
                                    "nonzero": sum((row[metric] or 0) > 0 for row in rows)}
                           for metric in ("FB", "LF")}}


def compare(research):
    cards, _, qwen, gpt = PAIRED["reconstruct"](research)
    root = research / "runs" / HERE.parent.name
    previous = root / "rpeval_generative_quality_regrade_v1/private/GPTFigure14_manifest.json"
    known = {(row["unit"]["root_id"], row["unit"]["method"]): row["request"] for row in READ(previous)["units"]}
    previous_judges = {"Qwen": qwen, "GPT-4.1": gpt, "GPT-4o-mini": DEEP["archived_mini"](root, cards, known)}
    new = {}
    for slug, alias in RUNNER["MODELS"]:
        path = root / HERE.name / "private" / slug / "EXACT_SCORES.json"
        if path.is_file():
            new[alias] = READ(path)
    result = {}
    for alias, grades in new.items():
        result[alias] = {"assigned_delta_bounds": {
            arm: {m: limits(cards, grades, m, arm) for m in METRICS}
            for arm in ARMS if arm != "QAMC"}, "rubric_consistency": rubric_consistency(cards, grades)}
    return {"new_aliases_with_attempted_scoring": list(new),
            "all_available_grader_intersection": MINI["cross"](cards, previous_judges | new) if new else {},
            "model_audits": result}


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
