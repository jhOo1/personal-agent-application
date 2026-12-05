"""Enumerate competitive source-count profiles under published grades on the nine matched roots."""
from itertools import product
import json
from pathlib import Path

TRACKS = ("beneficial_memory_usage", "cross_domain", "sycophancy")


def compare(calibration, proxy):
    systems = calibration["systems"]
    sizes, = {tuple(row[t]["assigned"] for t in TRACKS) for row in systems.values()}
    assert sum(sizes) == calibration["roots"]
    assert all(not cell.get("unresolved") for row in systems.values() for cell in row.values())
    released = {model: [row[t]["released_pass"] for t in TRACKS] for model, row in systems.items()}
    profiles = list(product(*(range(n + 1) for n in sizes)))
    def dominates(candidate, opponent):
        return all(a >= b for a, b in zip(candidate, opponent)) and any(a > b for a, b in zip(candidate, opponent))
    qualifying = [c for c in profiles if all(dominates(c, r) for r in released.values())]
    return dict(track_order=TRACKS, assigned=sizes, evaluated_profiles=len(profiles),
                released_external_passes=released,
                profiles_strictly_dominating_every_external=qualifying,
                observed_qamc_proxy_counts=[proxy["states"]["QAMC-P"][t]["pass"] for t in TRACKS])


if __name__ == "__main__":
    directory = Path(__file__).parent
    def load(name):
        return json.loads((directory/name).read_bytes())
    print(json.dumps(compare(load("FROZEN_OPPONENT_CALIBRATION.json"), load("FROZEN_EXTERNAL_REPEATS.json")), indent=2))
