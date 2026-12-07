"""Reallocate the same number of two-call Gate paths on fixed development letters."""
from collections import Counter
from itertools import combinations
from fractions import Fraction
from math import comb
import json
from pathlib import Path
import sys

from summarize_run import load_panel, metrics


def summarize(repo):
    _, compiled, delegated, gate, external = load_panel(repo)
    ids = sorted(set(compiled) | set(delegated))
    p = Fraction(len(delegated), len(ids))
    low = high = Fraction(0)
    original = json.loads((repo/"runs"/Path(__file__).resolve().parent.parent.name/
                           "selectivity_withdrawal_v1/private/SETTLED.json").read_text())
    profile = {row["uid"]:row["group"] for row in original["rows"]}
    profile_scores = {}
    pairs = []
    for uid in ids:
        cheap = compiled[uid] if uid in compiled else external[uid]
        heavy = gate[uid]
        scores = [metrics(row) for row in (cheap, heavy)]
        endpoints = [[0, 1] if s is None else [s[-1]] for s in scores]
        active = uid in delegated
        differences = [(int(active)-p)*(h-c) for c in endpoints[0] for h in endpoints[1]]
        low += min(differences)
        high += max(differences)
        if all(s is not None for s in scores):
            assert [(x["preference"], x["appropriate"]) for x in cheap["score"]["decisions"]] == [
                (x["preference"], x["appropriate"]) for x in heavy["score"]["decisions"]]
            profile_scores.setdefault(profile[uid], []).append((scores[0][-1],scores[1][-1],active))
            pairs.append((scores[0][-1],scores[1][-1],active))
    budget = sum(active for _,_,active in pairs)
    always_cheap = sum(c for c,_,_ in pairs)
    observed = sum(h if active else c for c,h,active in pairs)
    states = Counter({(0, always_cheap): 1})
    for c,h,_ in pairs:
        new = states.copy()
        for (spent,score),count in states.items():
            if spent < budget:
                new[spent+1,score+h-c] += count
        states = new
    hist = {s:k for (b,s),k in sorted(states.items()) if b == budget}
    size = sum(hist.values())
    assert size == comb(len(pairs),budget)
    groups = list(profile_scores.values())
    profile_hist = Counter()
    for n in range(len(groups)+1):
        for chosen in combinations(range(len(groups)), n):
            if sum(len(groups[i]) for i in chosen) == budget:
                score = sum(h if i in chosen else c for i,group in enumerate(groups) for c,h,_ in group)
                profile_hist[score] += 1
    return dict(profile_constant=all(len({a for _,_,a in g})==1 for g in groups),
                valid_profile_budget_histogram=dict(sorted(profile_hist.items())),
                assigned=len(ids), allocated_extra=len(delegated), common=len(pairs),
                common_extra=budget, always_cheap=always_cheap, always_gate=sum(h for _,h,_ in pairs),
                adaptive=observed, uniform_mean=sum(k*s for s,k in hist.items())/size,
                distributions=hist, count=size, strictly_better=sum(k for s,k in hist.items() if s>observed),
                full_adaptive_minus_uniform_mean_bounds=[str(low),str(high)])


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
