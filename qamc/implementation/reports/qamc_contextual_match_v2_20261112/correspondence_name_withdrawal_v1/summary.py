"""Compute observed nickname use and missing-answer bounds from the anonymous counts."""
from collections import Counter
import json
from pathlib import Path

def summarize(result):
    profiles = Counter()
    counts = {arm: Counter() for arm in ("FULL", "CUT")}
    for row in result["profile_rows"]:
        for arm, states in row.items():
            assert set(states) <= {"hit", "absent", "missing"} and sum(states.values()) == 3
            counts[arm].update(states)
        full, cut = (Counter(row[arm]) for arm in ("FULL", "CUT"))
        lower = full["hit"] - cut["hit"] - cut["missing"]
        upper = full["hit"] + full["missing"] - cut["hit"]
        category = "fewer_after_cut" if lower > 0 else "more_after_cut" if upper < 0 else "tie" if lower == upper == 0 else "unresolved"
        profiles[category] += 1
    assert sum(profiles.values()) == 10 and sum(map(lambda c: sum(c.values()), counts.values())) == result["requests"] == 60
    return dict(counts=counts, profiles=profiles)


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(Path(__file__).with_name("RESULTS.json").read_bytes())), indent=2, sort_keys=True))
