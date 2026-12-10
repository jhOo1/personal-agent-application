"""Resume a frozen sweep after repairing its grader-specific reporting adapter."""

import argparse
from collections import Counter
from pathlib import Path
from runpy import run_path

RUNNER = run_path(str(Path(__file__).with_name("trial.py")))
MINIMAX = RUNNER["MODELS"][0][1]


def summarize(cards, graders):
    """Summarize the current alias with the prior graders on each stratum."""
    current = graders[next(reversed(graders))]
    arms = RUNNER["ARMS"]
    reports = {}
    for stratum, ignore in (("all_ignore", True), ("any_applicable", False)):
        subset = {uid: card for uid, card in cards.items() if (card["stratum"] == "all_A") == ignore}
        macro_patterns = {}
        for arm in arms:
            patterns = Counter()
            for uid in subset:
                values = [scores[uid][arm]["Macro"] for scores in graders.values()]
                patterns["".join("?" if value is None else str(value) for value in values)] += 1
            macro_patterns[arm] = dict(sorted(patterns.items()))
        reports[stratum] = {
            "tasks": len(subset),
            "metrics": RUNNER["MINI"]["cross"](subset, graders),
            "nonzero_underuse": {arm: sum((current[uid][arm]["UPB"] or 0) > 0 for uid in subset) for arm in arms},
            "partial_feasibility": {arm: sum((current[uid][arm]["LF"] or 0) > 0 for uid in subset) for arm in arms},
            "macro_patterns": macro_patterns,
        }
    return reports


def resume(research, action):
    main = RUNNER["main"]
    runner_globals = main.__globals__
    run_model = runner_globals["run_model"]

    def run_remaining(root, private, slug, model, cards, known, graders, service, execute):
        # MiniMax had already settled before the local reporting exception.
        return run_model(root, private, slug, model, cards, known, graders, service, execute and model != MINIMAX)

    runner_globals["DEEP"]["summarize"] = summarize
    runner_globals["run_model"] = run_remaining
    main(research, action)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("run", "replay"))
    args = parser.parse_args()
    resume(args.research.resolve(), args.action)
