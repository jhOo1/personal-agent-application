"""Recompute stratum scores and cluster sensitivity from anonymous public sums."""
from collections import Counter,defaultdict
from pathlib import Path
from random import Random
import json

rows = json.loads(Path(__file__).with_name("GROUPS.json").read_bytes())
results = {}
for stratum in ["all",*sorted({r["stratum"] for r in rows})]:
    blocks = defaultdict(Counter)
    for row in rows:
        if stratum == "all" or row["stratum"] == stratum:
            blocks[row["group"]].update({k:v for k,v in row.items() if k not in ("group","stratum")})
    total = sum(blocks.values(),Counter())
    result = {"totals":total,"groups":len(blocks)}
    for track in ("detailed","figure14"):
        delta = [(b[track+"_integrated"]-b[track+"_query_only"],b["positions"]) for b in blocks.values()]
        gain = sum(d for d,n in delta)
        rng = Random(20261204)
        percentages = []
        for _ in range(10000):
            sample = rng.choices(delta,k=len(delta))
            num,den = map(sum,zip(*sample))
            percentages.append(100*num/den)
        percentages.sort()
        result[track] = dict(gain=gain,group_wins=sum(d>0 for d,n in delta),
            group_losses=sum(d<0 for d,n in delta),group_ties=sum(d==0 for d,n in delta),
            group_equal_mean_pp=round(sum(100*d/n for d,n in delta)/len(delta),2),
            omit_one_gain=[gain-max(d for d,n in delta),gain-min(d for d,n in delta)],
            group_bootstrap_pp=[round(percentages[249],2),round(percentages[9749],2)])
    signs = Counter()
    for block in blocks.values():
        comparison = []
        for track in ("detailed", "figure14"):
            difference = block[track+"_integrated"] - block[track+"_query_only"]
            comparison.append("win" if difference > 0 else "loss" if difference < 0 else "tie")
        signs["/".join(comparison)] += 1
    result["paired_template_directions"] = dict(sorted(signs.items()))
    results[stratum]=result
print(json.dumps(results,indent=2))
