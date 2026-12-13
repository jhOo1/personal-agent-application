"""Exact replay of fixed-budget access to history, conditional on archived drafts.

Run python -B frontier.py from this folder or from the manuscript source.
Only the standard library and the anonymous panel and mechanism files are used.
"""
from collections import Counter
from itertools import combinations, product
from math import comb, prod
from pathlib import Path
import argparse
import json
import runpy

HERE = Path(__file__).resolve().parent
SOURCE = HERE if (HERE / "panels.py").is_file() else (
    HERE.parents[2] / "manuscript" / "revisions" / "v4.1" / "source"
)
JUDGES = ("GLM", "DeepSeek")
ARMS = ("Empty", "Full")
SUIT = (0, 2)
EXACT = (1, 3)


def audit(folder, panels):
    """Match entire anonymous question blocks. The two files use different orders."""
    rows = panels["profiles"](folder)
    screened = panels["profiles"](folder, screened=True)
    keep = {r["question"] for r in screened}
    groups = {i + 1: rows[4*i:4*i+4] for i in sorted(keep)}
    assert len(groups) == 19 and [r for q in groups.values() for r in q[:3]] == screened
    missing = []
    panel_blocks = Counter()
    for q, group in groups.items():
        block = []
        for r in group:
            grades = []
            for arm, name in enumerate(ARMS):
                raw = r["planned"][arm]
                checked = r.get("recheck", {}).get(str(arm), raw)
                assert len(checked) == 10 and set(checked) <= set("01")
                assert all(x == "-" or x == y for x, y in zip(raw, checked))
                for j, judge in enumerate(JUDGES):
                    for field, a, b in (("uses", 0, 4), ("suitable", 4, 5)):
                        span = slice(5*j+a, 5*j+b)
                        if "-" in raw[span]:
                            missing.append(dict(question=q, profile=r["tag"], arm=name,
                                                judge=judge, field=field, recovered=checked[span]))
                grades.append(checked)
            block.append((r["labels"], r["visible"], tuple(grades) if r["tag"] != "D" else ()))
        panel_blocks[tuple(block)] += 1
    mechanism = json.loads((folder / "mechanism_compact.json").read_bytes())
    blocks = Counter(tuple((r["labels"], r["post"][0],
                            tuple("".join(pair) for pair in r.get("access", [])))
                           for r in group) for group in mechanism if "access" in group[0])
    assert blocks == panel_blocks
    assert [(m["profile"], m["arm"], m["judge"], m["field"]) for m in missing] == [
        ("C", "Empty", "GLM", "suitable"), ("A", "Full", "GLM", "uses")]
    return groups, missing


def candidates(group, score, recheck):
    """Take the two planned, fixed drafts and retain both graders' endpoint scores."""
    return [[tuple(x for j in range(2) for x in score(r, arm, j, recheck=recheck)[:2])
             for arm in ARMS] for r in group]


def options(group, score, recheck):
    """One vector per assignment. Distinct assignments can yield identical scores."""
    opened = tuple(i for i, r in enumerate(group) if "1" in r["visible"])
    cells = candidates(group, score, recheck)
    totals = {}

    def tags(indices):
        return "".join(group[i]["tag"] for i in indices)

    for indices in combinations(range(len(group)), len(opened)):
        chosen = (pair[int(i in indices)] for i, pair in enumerate(cells))
        totals[tags(indices)] = tuple(map(sum, zip(*chosen)))
    return tags(opened), totals


def convolve(local):
    """Count assignments by GLM (Suit, Exact) and DeepSeek (Suit, Exact)."""
    dist = Counter({(0, 0, 0, 0): 1})
    for group in local.values():
        new = Counter()
        for (a, b, c, d), n in dist.items():
            for (w, x, y, z), m in group.items():
                new[a+w, b+x, c+y, d+z] += n*m
        dist = new
    assert dist.total() == prod(group.total() for group in local.values())
    return dist


def maxima(dist):
    return tuple(map(max, zip(*dist)))


def optimal(dist, columns):
    best = maxima(dist)
    return Counter({v: n for v, n in dist.items() if all(v[i] == best[i] for i in columns)})


def comparison(dist, local, e, u):
    """Optimize Exact, score every tie on Suit, and check the reverse direction."""
    pairs = Counter()
    for v, count in dist.items():
        pairs[v[e], v[u]] += count
    top_e, top_u = maxima(pairs)
    tied = {b: n for (a, b), n in pairs.items() if a == top_e}
    reverse = {a: n for (a, b), n in pairs.items() if b == top_u}
    # An assignment is optimal iff its choice is optimal within each question.
    conflicts = {}
    for q, group in local.items():
        loss = maxima(group)[u] - maxima(optimal(group, (e,)))[u]
        if loss:
            conflicts[q] = loss
    assert sum(conflicts.values()) == top_u - max(tied)
    assert pairs[top_e, top_u] == prod(optimal(g, (e, u)).total() for g in local.values())
    frontier = []
    for a, b in sorted(pairs, reverse=True):
        if not frontier or b > frontier[-1][1]:
            frontier.append([a, b])
    return dict(max_exact=top_e, max_suitable=top_u, joint_optima=pairs[top_e, top_u],
                exact_optima=sum(tied.values()), suitable_optima=sum(reverse.values()),
                suitable_at_max_exact=sorted(tied.items()), best_suitable_at_max_exact=max(tied),
                suitable_loss=top_u-max(tied), exact_loss=top_e-max(reverse),
                suitable_loss_by_question=conflicts, frontier=frontier)


def consensus(dist, primary, secondary):
    """Require both graders to attain their individual maxima on the same assignment."""
    tied = optimal(dist, primary)
    if not tied:
        return dict(assignments=0)
    best, attainable = maxima(dist), maxima(tied)
    return dict(assignments=tied.total(), primary_max=[best[i] for i in primary],
                secondary_ceiling=[attainable[i] for i in secondary],
                secondary_loss=[best[i] - attainable[i] for i in secondary],
                attaining_both_ceilings=optimal(tied, secondary).total())


def witnesses(choices, observed):
    """Locate incompatible optima and count opened profiles that contain a Drive."""
    def drives(tags):
        return sum(t in "CD" for t in tags)

    conflict = {}
    lower = upper = 0
    for q, candidates in choices.items():
        target = maxima(candidates.values())
        exact, suit = [
            [s for s, v in candidates.items() if all(v[j] == target[j] for j in axes)]
            for axes in (EXACT, SUIT)
        ]
        assert exact and suit  # Within each objective the graders have common optima here.
        lower += min(map(drives, exact))
        upper += max(map(drives, exact))
        if target not in candidates.values():
            conflict[q] = dict(gate=observed[q], best_exact=exact, best_suitable=suit,
                               scores=candidates)
    return dict(drive_openings_gate=sum(map(drives, observed.values())),
                drive_openings_both_exact=[lower, upper], conflicts=conflict)


def pooled_budget(groups, score, recheck, k):
    """Sensitivity only. Allow the same total of k openings to move across questions."""
    cells = [pair for g in groups.values() for pair in candidates(g, score, recheck)]
    baseline = tuple(map(sum, zip(*(a for a, _ in cells))))
    deltas = [tuple(y-x for x, y in zip(a, b)) for a, b in cells]

    def select(primary, secondary=()):
        # Pick the k largest marginal gains, breaking ties on the secondary total.
        def key(d):
            return (sum(d[i] for i in primary), sum(d[i] for i in secondary))

        ordered = sorted(deltas, key=key, reverse=True)
        cut = key(ordered[k-1])
        ways = comb(sum(key(d) == cut for d in ordered), sum(key(d) == cut for d in ordered[:k]))
        return tuple(map(sum, zip(baseline, *ordered[:k]))), ways

    best = [select((i,))[0][i] for i in range(4)]

    def both(primary, secondary):
        scores, count = select(primary)
        assert all(scores[i] == best[i] for i in primary)
        ceiling = [select(primary, (j,))[0][j] for j in secondary]
        scores, ties = select(primary, secondary)
        assert [scores[j] for j in secondary] == ceiling
        return dict(assignments=count, primary_max=[best[i] for i in primary],
                    secondary_ceiling=ceiling, attaining_both_ceilings=ties,
                    secondary_loss=[best[j]-v for j, v in zip(secondary, ceiling)])

    losses = [[best[j]-select((i,), (j,))[0][j] for j in SUIT] for i in EXACT]
    return dict(assignments=comb(len(cells), k), both_exact=both(EXACT, SUIT),
                both_suitable=both(SUIT, EXACT), suitable_loss_by_exact_then_suit_judge=losses)


def analyze(groups, score, recheck):
    observations, choices, local = {}, {}, {}
    openings = Counter()
    for q, group in groups.items():
        observations[q], choices[q] = options(group, score, recheck)
        local[q] = Counter(choices[q].values())
        k = sum("1" in r["visible"] for r in group)
        openings[k] += 1
        assert local[q].total() == comb(len(group), k)
    gate = tuple(map(sum, zip(*(choices[q][s] for q, s in observations.items()))))
    dist = convolve(local)
    assert gate in dist
    margins = {}
    for i, name in enumerate(("GLM_suitable", "GLM_exact", "DeepSeek_suitable", "DeepSeek_exact")):
        tail = sum(n for v, n in dist.items() if v[i] >= gate[i])
        mean = sum(v[i]*n for v, n in dist.items()) / dist.total()
        margins[name] = dict(observed=gate[i], mean=mean, at_least_observed=tail,
                             total=dist.total(), fraction=tail/dist.total())
    pairs = {f"{JUDGES[i]}_exact_to_{JUDGES[j]}_suitable":
             comparison(dist, local, EXACT[i], SUIT[j]) for i, j in product(range(2), repeat=2)}
    budget = sum(k*n for k, n in openings.items())
    return dict(questions=len(groups), profiles=sum(map(len, groups.values())),
                openings=budget, budgets=dict(openings),
                assignments=dist.total(), gate=margins, comparisons=pairs,
                both_exact=consensus(dist, EXACT, SUIT), both_suitable=consensus(dist, SUIT, EXACT),
                all_four_optima=dist[maxima(dist)],
                witnesses=witnesses(choices, observations),
                pooled_sensitivity=pooled_budget(groups, score, recheck, budget),
                strictly_beat_gate_on_all_four=sum(n for v, n in dist.items()
                                                   if all(a > b for a, b in zip(v, gate))))


def report(folder=SOURCE):
    folder = Path(folder)
    panels = runpy.run_path(str(folder / "panels.py"))
    assert panels["JUDGES"] == JUDGES
    groups, missing = audit(folder, panels)
    incomplete = {m["question"] for m in missing}
    original = runpy.run_path(str(folder / "mechanism_evidence.py"))["report"](folder)["allocation"]
    out = dict(missing=missing, judge_order=JUDGES)
    for size in (3, 4):
        subset = {q: g[:size] for q, g in groups.items()}
        complete = {q: g for q, g in subset.items() if q not in incomplete}
        assert all("-" not in "".join(r["planned"][:2]) for g in complete.values() for r in g)
        for label, sample, recheck in (("recovered", subset, True), ("raw_zero", subset, False),
                                       ("complete", complete, False)):
            result = analyze(sample, panels["value"], recheck)
            out[f"{label}_{result['profiles']}"] = result
    main = out["recovered_57"]
    for endpoint in ("suitable", "exact"):
        for judge, ref in zip(JUDGES, original[endpoint]):
            assert main["gate"][f"{judge}_{endpoint}"] == ref
    assert main["openings"] == original["openings"] == 18
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to keep all verification checks enabled.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=SOURCE, help="directory containing panels.py")
    print(json.dumps(report(cli.parse_args().source), indent=2))
