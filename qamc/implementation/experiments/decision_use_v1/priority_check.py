"""Matched allocation controls and retrospective role analysis for the incumbent intent order."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from math import comb
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import require
from support_results import load
from profile_completion_results import reconstruct, describe
from priority_results import project
from profile_roles import extract, ROLE_HASH, ROLES


def changes(rows):
    return Counter(r["scores"]["one_record"]["Macro"] - r["scores"]["v41"]["Macro"]
                   for r in rows)


def distribution(events, k):
    """Number of size-k subsets for each net change. Every subset is equally likely."""
    require(set(events) <= {-1, 0, 1} and 0 <= k <= sum(events.values()), "Bad subset")
    counts = Counter()
    for wins in range(min(k, events[1]) + 1):
        for losses in range(min(k - wins, events[-1]) + 1):
            neutral = k - wins - losses
            if neutral <= events[0]:
                counts[wins - losses] += (comb(events[1], wins) * comb(events[-1], losses)
                                           * comb(events[0], neutral))
    require(sum(counts.values()) == comb(sum(events.values()), k), "Lost subsets")
    return counts


def combine(left, right):
    joint = Counter()
    for x, n in left.items():
        for y, m in right.items():
            joint[x + y] += n * m
    return joint


def quantile(weights, q):
    threshold = q * sum(weights.values())
    cumulative = 0
    for k, n in sorted(weights.items()):
        cumulative += n
        if cumulative >= threshold:
            return k
    raise ValueError("Unreachable quantile")


def allocate(pool, selected):
    """Keep the explicit and implicit quotas separately, with no reference labels."""
    weights = Counter({0: 1})
    expected = Counter()
    records = {}
    for style in ("explicit", "implicit"):
        group = [r for r in pool if r["label"].startswith(style + "-")]
        k = sum(r["label"] in selected for r in group)
        require(len(group) > 0, "Empty allocation group")
        records[style] = dict(pool=len(group), selected=k)
        events = changes(group)
        weights = combine(weights, distribution(events, k))
        fraction = Fraction(k, len(group))
        expected.update(dict(wins=events[1]*fraction, losses=events[-1]*fraction,
                             rewrites=sum(r["changed"] for r in group)*fraction))
    require(sum(r["selected"] for r in records.values()) == len(selected), "Unknown selection")
    chosen = [r for r in pool if r["label"] in selected]
    require(len(chosen) == len(selected), "Duplicate label")
    expected["net"] = expected["wins"] - expected["losses"]
    require(expected["net"] == Fraction(sum(v*n for v,n in weights.items()), sum(weights.values())),
            "Wrong allocation mean")
    return dict(quotas=records, actual=describe(chosen),
                expected={k:round(float(v), 4) for k,v in expected.items()},
                central_95=[quantile(weights, q) for q in (Fraction(1,40),Fraction(39,40))])


def make_cells():
    rows = reconstruct(load("profile_completion"))
    ranks = load("priority")
    _, broad = project(rows, ranks, "first")
    _, strict = project(rows, ranks, "both")
    eligible = set(broad)
    pool = [r for r in rows if r["label"] in eligible]
    require({r["label"] for r in pool if ranks[r["label"]]["order"] == "BCA"} == set(strict),
            "Order mismatch")
    cells = {}
    for row in pool:
        label = row["label"]
        style = label.split("-")[0]
        order = ranks[label]["order"]
        require(order in ("BAC", "BCA"), "Wrong incumbent rank")
        cells.setdefault(style + "_" + order, []).append(row)
    require(len(cells) == 4 and len(pool) == len(eligible), "Incomplete pool")
    rewritten = [r for r in pool if r["changed"]]
    controls = dict(read=allocate(pool, set(strict)),
                    write=allocate(rewritten, {r["label"] for r in rewritten if r["label"] in strict}))
    return cells, controls


def tally(rows):
    e = changes(rows)
    return dict(n=len(rows), switches=sum(r["changed"] for r in rows), wins=e[1], losses=e[-1])


def join(cells, labels):
    return {k: {role:tally([r for r in rows if labels[r["label"]] == role]) for role in ROLES}
            for k,rows in cells.items()}


def verify(data):
    cells, controls = make_cells()
    require(data["controls"] == controls and data["role_hash"] == ROLE_HASH, "Wrong controls or labels")
    require(set(cells) == set(data["roles"]), "Missing cell")
    result = {"BCA": {}, "BAC": {}}
    for label, rows in cells.items():
        order = label.split("_")[1]
        cell = data["roles"][label]
        require(set(cell) == set(ROLES), "Missing role")
        total = Counter()
        for role, stats in cell.items():
            require(set(stats) == set(tally([])) and all(type(v) is int and v >= 0 for v in stats.values())
                    and stats["wins"] + stats["losses"] <= stats["switches"] <= stats["n"] <= 50,
                    "Impossible role counts")
            result[order].setdefault(role, Counter()).update(stats)
            total.update(stats)
        require(total == Counter(tally(rows)), "Unmatched switch margins")
    for style in ("explicit", "implicit"):
        for role in ROLES:
            require(sum(data["roles"][style+"_"+order][role]["n"] for order in result) <= 50,
                    "Too many references")
    return {order:{role:dict(t) for role,t in r.items()} for order,r in result.items()}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.archive:
        cells, controls = make_cells()
        data = dict(controls=controls, roles=join(cells, extract(args.archive)), role_hash=ROLE_HASH)
    elif args.check:
        data = json.loads(args.check.read_bytes())
    else:
        p.error("Supply --archive or --check")
    print(verify(data))
    for name, item in data["controls"].items():
        print(name, item["quotas"], item["expected"], item["central_95"])
    if args.check:
        require(data == json.loads(args.check.read_bytes()), "Changed counts")
    if args.save:
        args.save.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
