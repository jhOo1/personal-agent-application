"""Complete the frozen delivery run while preserving native sampling settings."""

import argparse
from collections import defaultdict
import json

from qamc.common import sha
import trial_delivery as trial


def partition(wires):
    groups = defaultdict(dict)
    for key, request in wires.items():
        setting = request["model"], request["max_tokens"], request["temperature"]
        groups[setting][key] = request
    return groups


def execute(plan, live):
    if not (trial.PRIVATE / "ROUTES.json").is_file():
        raise ValueError("the original shared route must finish before resuming")
    original = trial.ENGINE.stage

    def stage(name, wires, identity, dispatch, ledger, cache=None):
        if name == "Route":
            return original(name, wires, identity, False, ledger, cache)
        groups = partition(wires)
        if len(groups) <= 1:
            return original(name, wires, identity, dispatch, ledger, cache)
        cap = trial.ENGINE.CAP[name]
        if len(wires) > cap or (trial.PRIVATE / f"{name}_MANIFEST.json").exists():
            raise ValueError(f"cannot partition an over-cap or already-dispatched {name} stage")
        result = {}
        for setting, group in sorted(groups.items()):
            batch = f"{name}_{sha(setting)[:12]}"
            trial.ENGINE.CAP[batch] = len(group)
            try:
                result.update(original(batch, group, identity, dispatch, ledger, cache))
            finally:
                trial.ENGINE.CAP.pop(batch)
        return result

    trial.ENGINE.stage = stage
    try:
        return trial.execute(plan, live)
    finally:
        trial.ENGINE.stage = original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("resume", "replay-resumed"))
    live = parser.parse_args().action == "resume"
    plan = trial.prepare()
    if trial.read(trial.PRIVATE / "FROZEN.json") != plan:
        raise ValueError("the delivery plan changed")
    outcome = execute(plan, live)
    print(json.dumps(trial.summary(plan, outcome), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
