"""Descriptive, task-level paired differences. Cluster exact shared memories."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
from random import Random

from panel import baseline as b, partition, shared_memory_groups


def sign_tail(deltas):
    """Two-sided exact sign randomization on cluster totals, conditional on their magnitudes."""
    counts = Counter({0: 1})
    for step in deltas:
        if not step:
            continue
        nxt = Counter()
        for state, n in counts.items():
            nxt[state - step] += n
            nxt[state + step] += n
        counts = nxt
    obs = abs(sum(deltas))
    return float(Fraction(sum(n for change, n in counts.items() if abs(change) >= obs),
                          sum(counts.values())))


def describe(group, seed=20261215, draws=10000):
    # Resample whole clusters, calculating a task-weighted difference each time.
    pairs = [(sum(v), len(v)) for _, v in sorted(group.items())]
    diff = [s for s, _ in pairs]
    n = sum(m for _, m in pairs)
    rng = Random(seed)
    boot = []
    for _ in range(draws):
        sample = rng.choices(pairs, k=len(pairs))
        boot.append(100 * sum(v[0] for v in sample) / sum(v[1] for v in sample))
    boot.sort()
    return dict(n=n, clusters=len(pairs), pp=round(100 * sum(diff) / n, 2),
                interval=[round(boot[int(draws * p)], 2) for p in (.025, .975)],
                sign_tail=sign_tail(diff))


def compare(root, cases):
    _, dev, _ = partition(root)
    assert sorted(item["i"] for item in cases) == dev
    raw = [json.loads(line) for line in (root / "persist.jsonl").read_bytes().splitlines()]
    groups = shared_memory_groups(raw)
    mapping = {i: g[0] for g in groups for i in g}
    result = {}
    for t in b.persist.TRACKS:
        items = [row for row in cases if row["track"] == t]
        result[t] = {}
        for a, z in (("scoped", "open"), ("scoped", "QAMC"), ("bound", "scoped"),
                     ("bound_routed", "QAMC"), ("bound_routed", "MEMGATE")):
            if a.replace("_routed", "") not in items[0]["ratings"]:
                continue
            groups = defaultdict(list)
            for row in items:
                def passed(name):
                    if name.endswith("_routed"):
                        name = name[:-7] if row["routed"] else "QAMC"
                    return int(b.persist.verdict(t, row["ratings"][name]))
                groups[mapping[row["i"]]].append(passed(a) - passed(z))
            result[t][a + "_vs_" + z] = describe(groups)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("ledger", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    summaries = compare(args.root, json.loads(args.ledger.read_bytes())["cases"])
    if args.out:
        b.fill.save(args.out, summaries)
    for t, pairs in summaries.items():
        for name, stats in pairs.items():
            print(t, name, stats)
