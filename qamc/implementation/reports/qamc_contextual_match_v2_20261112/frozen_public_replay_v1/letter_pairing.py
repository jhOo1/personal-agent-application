"""Paired joint-pass differences; an identical physical draw has one unknown outcome."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path


def summarize(groups, column, only_distinct=False):
    pooled = Counter()
    profile = []
    for letters in groups:
        counts = Counter()
        for same_gate, draws in letters:
            shared = same_gate and column == 1
            if shared and only_distinct:
                continue
            for row in draws:
                a, b = row[0], row[column]
                assert a in (0, 1, None) and b in (0, 1, None)
                counts["assigned"] += 1
                if shared:
                    assert a == b
                    counts["shared"] += 1
                if None not in (a, b):
                    counts["win" if a > b else "loss" if b > a else "tie"] += 1
                if not shared:
                    counts["lower"] += (0 if a is None else a) - (1 if b is None else b)
                    counts["upper"] += (1 if a is None else a) - (0 if b is None else b)
        if counts["assigned"]:
            profile.append([Fraction(counts[k], counts["assigned"]) for k in ("lower", "upper")])
            pooled.update(counts)
    return dict(assigned=pooled["assigned"], shared=pooled["shared"],
                observed=[pooled[k] for k in ("win", "tie", "loss")],
                difference_bounds=[pooled[k] for k in ("lower", "upper")],
                profiles=len(profile), profile_equal_rate_bounds=[
                    str(sum(p[j] for p in profile) / len(profile)) for j in range(2)] if profile else [])


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("LETTER_PAIRING_ROWS.json").read_bytes())
    print(json.dumps(dict(gate=summarize(rows, 1), distinct_gate=summarize(rows, 1, True),
                          selectivity=summarize(rows, 2)), indent=2))
