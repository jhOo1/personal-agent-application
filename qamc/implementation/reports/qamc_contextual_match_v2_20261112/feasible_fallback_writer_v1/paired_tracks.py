"""Compare complete paired writer grades on the 58 admitted development tasks."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys


def direction(delta):
    return "gain" if delta > 0 else "loss" if delta < 0 else "tie"


def compare(root):
    archive = json.loads((root / "feasible_fallback_writer_v1/private/SETTLED.json").read_bytes())
    cards = json.loads((root / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    groups = defaultdict(Counter)
    outcomes = defaultdict(Counter)
    scored = Counter()
    for uid in archive["writers"]:
        card = cards[uid]
        differences = []
        for template in ("DetailedJudge", "Figure14Judge"):
            grades = archive["grades"][template][uid]
            values = []
            for arm in ("GENERAL", "FEASIBLE"):
                grade = grades[arm]
                assert grade["status"] == "OK"
                match = grade.get("match", grade)
                assert match["positions"] == len(card["sources"])
                values.append(match["matched"])
            differences.append(values[1] - values[0])
        pattern = "/".join(direction(d) for d in differences)
        for subset in ("all", card["stratum"]):
            outcomes[subset][pattern] += 1
            scored[subset] += len(card["sources"])
        for i, delta in enumerate(differences):
            groups[card["group"]][i] += delta
    grouped = Counter("/".join(direction(v[i]) for i in (0, 1)) for v in groups.values())
    assert sum(outcomes["all"].values()) == 58
    return dict(order=["Detailed", "Figure14"], comparison="FEASIBLE minus GENERAL",
                positions=scored, task_counts=outcomes, source_group_counts=grouped)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2, sort_keys=True))
