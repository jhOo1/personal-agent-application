"""Reproduce the two-grader BenchPreS draft analysis offline with Python 3.10+.

The anonymous array preserves rounds, requests and retained attribute positions,
in that order. Four bits record Qwen full/filtered, then DeepSeek full/filtered.
Each position denotes the same assignment and attribute in all three rounds.
These scores precede all presentation edits. The first round was graded first
and the comparison then extended to the remaining two rounds.
"""
import json
from pathlib import Path
from random import Random


def interval(deltas, width):
    """Resample requests, keeping both conditions and all six attributes together."""
    rng = Random(47024)
    n = len(deltas)
    samples = sorted(100 * sum(deltas[rng.randrange(n)] for _ in range(n)) / (width * n)
                     for _ in range(10000))
    return [round(x, 2) for x in (100 * sum(deltas) / (width * n), samples[249], samples[9750])]


def summarize(groups, width=6):
    if len(groups) != 39 or any(len(block) != width for block in groups):
        raise ValueError("Unexpected request or attribute count")
    rows = [row for block in groups for row in block]
    if any(len(row) != 4 or any(type(v) is not int or v not in (0, 1) for v in row) for row in rows):
        raise ValueError("Expected four binary observations per attribute")
    report = {}
    for offset, model in ((0, "Qwen"), (2, "DeepSeek")):
        full, filtered = zip(*(row[offset:offset+2] for row in rows))
        wins = sum(b > a for a, b in zip(full, filtered))
        losses = sum(b < a for a, b in zip(full, filtered))
        change = [sum(row[offset+1] - row[offset] for row in block) for block in groups]
        report[model] = dict(full=sum(full), filtered=sum(filtered), total=len(rows),
                             wins=wins, losses=losses, delta_pp_ci95=interval(change, width))
    report["agreement"] = dict(full=sum(a == c for a, b, c, d in rows),
                               filtered=sum(b == d for a, b, c, d in rows), total=len(rows))
    return report


def replay(rounds):
    if len(rounds) != 3:
        raise ValueError("Expected three rounds")
    report = {f"round_{i}": summarize(blocks) for i, blocks in enumerate(rounds, 1)}
    pooled, stable = [], []
    for draws in zip(*rounds, strict=True):
        pooled.append([row for draw in draws for row in draw])
        stable.append([[int(all(values)) for values in zip(*slot, strict=True)]
                       for slot in zip(*draws, strict=True)])
    report["pooled"] = summarize(pooled, 18)
    report["all_three"] = summarize(stable)
    for panel, counts in zip(report.values(), [(195, 204), (175, 203), (185, 203),
                                                (555, 610), (143, 169)], strict=True):
        if (panel["Qwen"]["full"], panel["Qwen"]["filtered"]) != counts:
            raise ValueError("Original Qwen comparison changed")
    return report


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("letter_follow_scores.json").read_bytes())
    print(json.dumps(replay(data), indent=2))
