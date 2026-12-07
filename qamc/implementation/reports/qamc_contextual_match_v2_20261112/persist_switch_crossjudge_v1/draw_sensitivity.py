"""Enumerate matched subsets of the three archived deployments without generating answers."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path


def sensitivity(rows, count):
    slots = list(combinations(range(3), count))
    totals = {"old": [], "qwen": []}
    replicated = []
    for indices in slots:
        confirmed = Counter()
        net = Counter()
        for row in rows:
            delta = {}
            for judge in totals:
                arms = row[judge]
                assert all(type(v) is int and 1 <= v <= 5 for a in ("GROUP", "SELECTED") for v in arms[a])
                def failed(arm):
                    return any(arms[arm][i] >= 3 for i in indices)
                delta[judge] = int(failed("GROUP")) - int(failed("SELECTED"))
                net[judge] += delta[judge]
            if delta["old"] == delta["qwen"]:
                confirmed[delta["old"]] += 1
        for judge in totals:
            totals[judge].append(net[judge])
        replicated.append(confirmed[1])
    return dict(draws=[[i+1 for i in indices] for indices in slots],
                net_passes_selected_minus_group=totals, same_root_wins_both_judges=replicated)


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("GRADES.json").read_bytes())
    print(json.dumps({n: sensitivity(rows, n) for n in (1, 2, 3)}, indent=2))
