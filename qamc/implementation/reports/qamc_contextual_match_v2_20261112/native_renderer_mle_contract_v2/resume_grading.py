"""Resume the frozen crossover after its scorer callback rejected the cache argument."""

import argparse
import json

import complete_mle as trial
import renderer_cross as cross


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("resume", "replay"))
    live = parser.parse_args().action == "resume"
    pin, source, old = trial.prepare()
    if trial.READ(trial.PRIVATE / "FROZEN.json") != pin:
        raise ValueError("frozen MLE experiment changed")
    # Both physical generation stages must be terminal before any score is dispatched.
    for stage in ("MLE", "Actor"):
        manifest = trial.READ(trial.PRIVATE / f"{stage}_MANIFEST.json")
        actual = [trial.READ(p) for p in (trial.RUN / stage / "visible").glob("*/record.json")]
        if len(manifest["units"]) != 7 or len(actual) != 7 or any(r["status"] != "OK" for r in actual):
            raise ValueError(f"{stage} is not a complete generated inventory")
    generation_stage = trial.ENGINE.stage
    original_grader = trial.grading
    scoring_cache = {}

    def stage(name, wires, identity, dispatch, ledger, cache=None):
        if name in ("MLE", "Actor"):
            return generation_stage(name, wires, identity, False, ledger, cache)
        if name != "PersistNative":
            raise ValueError("unexpected scoring stage")
        return generation_stage(name, wires, identity, dispatch, ledger, scoring_cache[name])

    def grading(rows, submit):
        def score(name, wires, cache=None):
            if not wires:
                return {}
            scoring_cache[name] = cache
            return submit(name, wires)
        return original_grader(rows, score)

    trial.ENGINE.stage = stage
    trial.grading = grading
    try:
        outcome = trial.execute(pin, source, old, live)
    finally:
        trial.ENGINE.stage = generation_stage
        trial.grading = original_grader
    print(json.dumps(cross.summarize(source, outcome), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
