"""Reassign a fixed number of archived writer draws within matched blocks."""
from collections import defaultdict
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations, product
import json
from math import comb, prod
from pathlib import Path
from random import Random

with redirect_stdout(StringIO()):
    import grounded_replay as replay

HERE = Path(__file__).resolve().parent
assert replay.out == json.loads((HERE / "GROUNDED_COMPACT.json").read_text()) or json.loads(json.dumps(replay.out)) == json.loads((HERE / "GROUNDED_COMPACT.json").read_text())
ids = sorted(replay.altered)
common = replay.common
scores = replay.scores
names = ("Detailed", "Figure14", "B_pairs", "C_pairs", "all_pairs", "Detailed_UPB")
def measure(selected):
    exact = {}
    totals = [0] * len(names)
    for u in common:
        cell = scores[u]["candidate" if u in selected else "base"]
        detailed, figure = (cell[t] for t in replay.tracks)
        totals[0] += detailed["matched"]
        totals[1] += figure["matched"]
        totals[5] += detailed["metrics"]["UPB"]
        exact[u] = detailed["exact"] and figure["exact"]
    for i, p in replay.pairs:
        if exact[i] and exact[p]:
            totals[2 if replay.cards[p]["stratum"] == "B_only" else 3] += 1
    totals[4] = totals[2] + totals[3]
    return totals

def reference(blocks):
    groups = [(group, len(set(group) & replay.selected)) for group in blocks.values()]
    size = prod(comb(len(group), k) for group, k in groups)
    fixed = {u for group, k in groups if k == len(group) for u in group}
    mixed = [(group,k) for group,k in groups if 0 < k < len(group)]
    rng = Random(20261203)
    if size <= 10000:
        assignments = product(*(combinations(group,k) for group,k in mixed))
    else:
        assignments = ([rng.sample(group,k) for group,k in mixed] for _ in range(10000))
    draws = []
    for assignment in assignments:
        chosen = fixed.union(*assignment)
        assert len(chosen) == len(replay.selected)
        draws.append(measure(chosen))
    means = [round(sum(col)/len(draws),3) for col in zip(*draws)]
    return {"assignments_possible":size, "draws":len(draws), "exchangeable_rows":sum(len(g) for g,k in mixed),
            "mixed_blocks":len(mixed), "mean":dict(zip(names,means)),
            "joint_at_least_observed":sum(v[4]>=observed[4] for v in draws),
            "both_position_and_joint_at_least_observed":sum(all(v[i]>=observed[i] for i in (0,1,4)) for v in draws)}

observed = measure(replay.selected)
result = {"observed":dict(zip(names, observed))}
blocks = defaultdict(list)
nested = defaultdict(list)
for u in ids:
    group = replay.cards[u]["group"]
    body = replay.pin["bodies"][replay.altered[u]]
    n = len(json.loads(body["messages"][1]["content"])["history"])
    blocks[group].append(u)
    nested[group,n].append(u)
for name, partition in (("source",blocks), ("count_only",{"all":ids}), ("source_and_packet_size",nested)):
    result[name] = reference(partition)
print(json.dumps(result, indent=2))
