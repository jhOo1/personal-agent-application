"""Descriptive paired source-group bootstrap of the frozen five-system development comparison."""
from collections import defaultdict
import json
from pathlib import Path
from random import Random

rows = json.loads(Path(__file__).with_name("ANCHOR_DEVELOPMENT_ROWS.json").read_bytes())
common = [r for r in rows if all(None not in scores for scores in r["scores"].values())]
groups = defaultdict(list)
for row in common:
    groups[row["group"]].append(row)
assert len(common) == 147
opponents = ("rp", "empty")
blocks = []
for group in sorted(groups):
    block = groups[group]
    delta = [sum(r["scores"]["anchor"][i] - r["scores"][op][i] for r in block)
             for op in opponents for i in range(2)]
    blocks.append([sum(r["positions"] for r in block), *delta])

rng = Random(20261204)
samples = [[] for _ in range(4)]
for _ in range(10000):
    total, *delta = map(sum, zip(*rng.choices(blocks, k=len(blocks))))
    for values, d in zip(samples, delta):
        values.append(100*d/total)
intervals = []
for sample in samples:
    ordered = sorted(sample)
    intervals.append([round(ordered[249], 2), round(ordered[9749], 2)])
print(json.dumps(dict(groups=len(groups), tasks=len(common), draws=10000,
                      percentile_intervals_pp=dict(zip(("rp_detailed", "rp_figure14",
                                                        "empty_detailed", "empty_figure14"), intervals))), indent=2))
