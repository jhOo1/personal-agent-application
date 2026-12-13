"""Exact certificates for fixed-budget access. Requires frontier.py and its inputs."""
from itertools import combinations, product
from math import comb
from pathlib import Path
import json
import runpy

import frontier as f


def bounds(values, k):
    """All maximizing sets of size k must include required and lie in eligible."""
    n = len(values)
    if not 0 <= k <= n:
        raise ValueError("Infeasible budget")
    if k == 0:
        return set(), set()
    cutoff = sorted(values, reverse=True)[k - 1]
    return ({i for i, x in enumerate(values) if x > cutoff},
            {i for i, x in enumerate(values) if x >= cutoff})


def certificate(deltas, k, targets):
    """Intersect exact maximizers across columns, preserving all ties."""
    required, eligible = set(), set(range(len(deltas)))
    for j in targets:
        a, b = bounds([row[j] for row in deltas], k)
        required |= a
        eligible &= b
    if required <= eligible and len(required) <= k <= len(eligible):
        return required, eligible, comb(len(eligible - required), k - len(required))
    return required, eligible, 0


def ceiling(deltas, k, targets, j):
    """Maximize column j among all methods optimal for every target."""
    a, b, count = certificate(deltas, k, targets)
    if not count:
        return None
    extra = sorted((deltas[i][j] for i in b - a), reverse=True)
    return sum(deltas[i][j] for i in a) + sum(extra[:k - len(a)])


def evaluate(groups, score, recheck):
    # Index order is GLM Suit, GLM Exact, DeepSeek Suit, DeepSeek Exact.
    tied = {mask: 1 for mask in (f.EXACT, f.SUIT, (0, 1, 2, 3))}
    costs = [[0, 0] for _ in range(3)]
    conflicts, gate, policy = {}, [0]*4, {(0, 0, 0, 0): 0}
    for q, block in groups.items():
        tag, rows = f.options(block, score, recheck)
        k = len(tag)
        pairs = f.candidates(block, score, recheck)
        deltas = [tuple(y-x for x, y in zip(a, b)) for a, b in pairs]
        for mask in tied:
            required, eligible, count = certificate(deltas, k, mask)
            assert count == f.optimal(f.Counter(rows.values()), mask).total()
            tied[mask] *= count
            if not count:
                conflicts[q] = dict(k=k, required=sorted(required), eligible=sorted(eligible),
                                    deltas=deltas)
        for i, obj in enumerate(((1,), (3,), f.EXACT)):
            for v, j in enumerate(f.SUIT):
                costs[i][v] += ceiling(deltas, k, (), j) - ceiling(deltas, k, obj, j)
        gate = [x + y for x, y in zip(gate, rows[tag])]
        nxt = {}
        for a, distance in policy.items():
            for selected, b in rows.items():
                total = tuple(map(sum, zip(a, b)))
                steps = distance + len(set(tag) - set(selected))
                nxt[total] = min(steps, nxt.get(total, steps))
        policy = nxt
    top = f.maxima(policy)
    allowed = {x: n for x, n in policy.items() if all(x[j] >= gate[j] for j in f.EXACT)}
    best = f.maxima(allowed)
    ties = [x for x in allowed if all(x[j] == best[j] for j in f.SUIT)]
    assert ties
    return dict(questions=len(groups), gate=gate, upper=top, exact_optima=tied[f.EXACT],
                suit_optima=tied[f.SUIT], simultaneous=tied[(0, 1, 2, 3)],
                conflicts=conflicts, suitability_cost=costs,
                compulsory=[top[j]-best[j] for j in f.SUIT],
                avoidable=[best[j]-gate[j] for j in f.SUIT],
                nearest_repair=min(allowed[x] for x in ties))


def test():
    # Exhaustive tiny cases, including flat scores, empty and full exposure.
    for n in range(1, 5):
        for raw in product((-1, 0, 1), repeat=2*n):
            d = list(zip(raw[::2], raw[1::2]))
            for k in range(n+1):
                rows = {sel: tuple(sum(d[i][j] for i in sel) for j in (0, 1))
                        for sel in combinations(range(n), k)}
                top = f.maxima(rows.values())
                a, b, count = certificate(d, k, (0, 1))
                actual = {sel for sel, v in rows.items() if v == top}
                assert count == len(actual)
                assert actual == {sel for sel in rows if a <= set(sel) <= b}
                assert ceiling(d, k, (0,), 1) == max(v[1] for v in rows.values() if v[0] == top[0])


def report(folder=f.SOURCE):
    folder = Path(folder)
    panels = runpy.run_path(str(folder / "panels.py"))
    groups, missing = f.audit(folder, panels)
    omit = {m["question"] for m in missing}
    original = f.report(folder)
    out = {}
    for m in (3, 4):
        allrows = {q: group[:m] for q, group in groups.items()}
        complete = {q: b for q, b in allrows.items() if q not in omit}
        for label, sample, check in (("recovered", allrows, True), ("raw_zero", allrows, False),
                                     ("complete", complete, False)):
            key = f"{label}_{m*len(sample)}"
            r = evaluate(sample, panels["value"], check)
            ref = original[key]
            assert r["simultaneous"] == ref["all_four_optima"]
            assert r["exact_optima"] == ref["both_exact"]["assignments"]
            assert r["suit_optima"] == ref["both_suitable"]["assignments"]
            assert r["suitability_cost"][-1] == ref["both_exact"]["secondary_loss"]
            assert [x for row in r["suitability_cost"][:2] for x in row] == [
                c["suitable_loss"] for c in ref["comparisons"].values()]
            out[key] = r
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O.")
    test()
    print(json.dumps(report(), indent=2))
