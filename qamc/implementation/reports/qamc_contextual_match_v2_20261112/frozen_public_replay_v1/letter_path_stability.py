"""Retrospective writer comparisons on three complete paired draws per letter."""
from collections import Counter
import json
from pathlib import Path


def summarize(groups):
    totals = Counter()
    acting = Counter()
    choices = ("integrated", "gate", "old_hybrid", "selectivity")
    for letters in groups:
        stable_group = False
        for paths in letters:
            assert len(paths) == len(choices) and all(len(row) == 3 and set(row) <= {0,1} for row in paths)
            totals["letters"] += 1
            for name, outcomes in zip(choices, paths):
                totals[name] += sum(outcomes)
            totals["per_letter_upper"] += max(map(sum, paths))
            diffs = [[a-b for a,b in zip(row,paths[0])] for row in paths[1:]]
            stable = any(d.count(1)>=2 and -1 not in d for d in diffs)
            totals["letters_with_repeat_gain"] += stable
            stable_group |= stable
            for j in range(3):
                index = max(range(len(paths)), key=lambda k:sum(paths[k])-paths[k][j])
                totals["two_draw_choice"] += paths[index][j]
                totals["per_draw_upper"] += max(row[j] for row in paths)
                acting[choices[index]] += 1
        totals["profiles_with_repeat_gain"] += stable_group
    assert totals["letters"] == 22 and totals["integrated"] == totals["gate"]
    assert totals["per_draw_upper"] >= totals["per_letter_upper"] >= totals["integrated"]
    return dict(totals=totals, two_draw_choices=acting)


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(Path(__file__).with_name("letter_paths.json").read_text())),indent=2))
