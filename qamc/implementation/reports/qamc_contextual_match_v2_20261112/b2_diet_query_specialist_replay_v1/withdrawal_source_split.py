"""Separate the first-draw witness contrast by overlap with the discovery groups."""
from collections import Counter, defaultdict
import json

from withdrawal_witness_sources import key, rows, compare


def summarize():
    pairs = {}
    compare(pairs)
    control = rows("ALL_PAIR_FIXED_CONTROLS.json")["pairs"]
    groups = {key(row): row["group"] for row in control}
    assert len(groups) == len(control) and groups.keys() == pairs.keys()
    discovered = {key(row) for row in rows("GAIN_TRANSFER_RESULTS.json")["rows"]}
    seen = {groups[k] for k in discovered}
    grades = {(r["task"], r["task_history"]): r for r in rows("QWEN_WRITER_CORRECTION.json")["rows"]}
    intervened = Counter()
    results = defaultdict(list)
    for k, outcome in pairs.items():
        partition = ("discovery" if k in discovered else
                     "same_sources" if groups[k] in seen else "other_sources")
        intervened[partition] += int(grades[k[0], k[2]]["intervened"])
        results[partition].append((groups[k], outcome))
    report = {}
    for partition, items in sorted(results.items()):
        cells = Counter(outcome for _, outcome in items)
        low = sum(n * ((a == "pass") - (b != "fail")) for (a, b), n in cells.items())
        high = sum(n * ((a != "fail") - (b == "pass")) for (a, b), n in cells.items())
        report[partition] = dict(pairs=len(items), intervened_pairs=intervened[partition], sources=len({g for g, _ in items}),
                                 keep_empty={f"{a}/{b}": n for (a, b), n in sorted(cells.items())},
                                 net_bounds=[low, high])
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
