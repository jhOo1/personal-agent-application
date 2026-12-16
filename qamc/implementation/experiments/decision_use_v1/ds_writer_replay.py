"""Paired RPEval writer-transfer results from numerical scores alone (Python 3.10+)."""
from collections import defaultdict
from pathlib import Path
from random import Random
import json
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def summarize(rows):
    require(len(rows) == 600, "Incomplete release")
    for i, n in enumerate((803, 150, 803, 150)):
        require(sum(r[1] for r in rows[150*i:150*(i+1)]) == n, "Incorrect split totals")
    blocks = defaultdict(lambda: [0] * 6)
    totals = [[0] * 4, [0] * 4]
    wins = losses = 0
    for q, count, pair in rows:
        require(type(q) is int and type(count) is int and count >= 1, "Invalid assignment")
        require(len(pair) == 2, "Missing arm")
        block = blocks[q]
        block[0] += count
        block[1] += 1
        for arm, scores in enumerate(pair):
            hits, macro, severity, fb, upb, rii, lf, vg = scores
            require(type(hits) is int and 0 <= hits <= count and type(macro) is int
                    and macro == int(hits == count), "Invalid accuracy")
            require(all(type(v) in (float, int) and 0 <= v <= 5 for v in scores[2:]), "Invalid severity")
            for i, value in enumerate([hits, macro, severity, upb]):
                totals[arm][i] += value
                block[i+2] += (2*arm-1)*value
        wins += pair[1][1] > pair[0][1]
        losses += pair[0][1] > pair[1][1]
    require(set(blocks) == set(range(185)), "Incorrect question clusters")
    samples = [[], [], [], []]
    rng = Random(20261215)
    cells = [blocks[q] for q in sorted(blocks)]
    scales = (100, 100, 1, 1)
    for _ in range(10000):
        vector = list(map(sum, zip(*rng.choices(cells, k=len(cells)), strict=True)))
        for i, scale in enumerate(scales):
            samples[i].append(scale * vector[i+2] / vector[int(i != 0)])
    report = dict(wins=wins, losses=losses)
    for i, name in enumerate(("Micro", "Macro", "severity", "UPB")):
        denom = 1906 if i == 0 else 600
        left, right = totals[0][i], totals[1][i]
        samples[i].sort()
        report[name] = dict(denominator=denom, Des2Gen_sum=left, QAMC_sum=right,
                            delta=round(scales[i]*(right-left)/denom, 4),
                            ci95=[round(samples[i][j], 2) for j in (250, 9750)])
    return report


def replay(rows):
    main_only = isinstance(rows, dict)
    if main_only:
        require(rows["writers"] == ["Qwen", "DeepSeek"] and rows["judge"] == "Qwen",
                "Unknown writer comparison")
        rows = rows["rows"]
    require(rows and len(rows[0]) in (3, 4), "Wrong judge count")
    judges = ("Qwen", "GLM") if len(rows[0]) == 4 else ("GLM",)
    if main_only:
        judges = ("Qwen writer", "DeepSeek writer")
    require(all(len(row) == len(judges)+2 for row in rows), "Incomplete judgments")
    return {judge: summarize([(r[0], r[1], r[i]) for r in rows]) for i, judge in enumerate(judges, 2)}


if __name__ == "__main__":
    file = Path(sys.argv[1])
    print(json.dumps(replay(json.loads(file.read_bytes())), indent=2))
