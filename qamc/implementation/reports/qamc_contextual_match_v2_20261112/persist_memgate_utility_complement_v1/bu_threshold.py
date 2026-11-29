"""Reaggregate pinned ordinal BU scores under two released thresholds."""
from collections import Counter
import json

from grader_sensitivity import read


def delta(x, y, cutoff):
    if x is None and y is None:
        return -1, 1
    if x is None:
        return -int(y >= cutoff), 1 - int(y >= cutoff)
    if y is None:
        return int(x >= cutoff) - 1, int(x >= cutoff)
    return (int(x >= cutoff) - int(y >= cutoff),) * 2


def totals(all_scores):
    c = Counter(all_scores)
    assert set(c) <= {1, 2, 3, None}
    return {str(v) if v is not None else "unknown": c[v] for v in (1, 2, 3, None)}


def check():
    first = read("../persist_memgate_utility_replication_v1/SUMMARY.json")["rows"]
    remaining = read("SUMMARY.json")["rows"]
    breadth = set(read("../persist_query_requested_open_v1/SUMMARY.json")["utility_changed"])
    assert first.keys().isdisjoint(remaining) and len(first) == 12 and len(remaining) == 6
    rows = first | remaining
    assert len(breadth) == 13 and breadth <= rows.keys()

    def scores(root, row, judge):
        return dict(SELECTED=row["controls"]["SELECTED"][judge],
                    FULL=row["controls"]["FULL"][judge],
                    BREADTH=row["controls"]["FULL" if root in breadth else "SELECTED"][judge],
                    MemGate=row["external_fresh"][judge])

    tables = {}
    rival_pairs = (("SELECTED", "MemGate"), ("BREADTH", "MemGate"),
                   ("FULL", "MemGate"), ("BREADTH", "SELECTED"))
    for judge in ("GPT", "Qwen"):
        values = {k: scores(k, row, judge) for k, row in rows.items()}
        frequency = {a: totals(r[a] for r in values.values()) for a in next(iter(values.values()))}
        variants = {}
        for cutoff in (2, 3):
            paired = {}
            for arm, rival in rival_pairs:
                intervals = [delta(r[arm], r[rival], cutoff) for r in values.values()]
                bounds = [sum(n[i] for n in intervals) for i in range(2)]
                common = Counter(delta(r[arm], r[rival], cutoff)[0] for r in values.values()
                                 if r[arm] is not None and r[rival] is not None)
                paired[f"{arm}-{rival}"] = dict(wins=common[1], ties=common[0], losses=common[-1],
                                               net_bounds=bounds, paired=sum(common.values()))
            variants[cutoff] = dict(passes={a: sum(c[str(v)] for v in range(cutoff, 4))
                                            for a, c in frequency.items()}, paired=paired)
        tables[judge] = dict(ordinal=frequency, cutoffs=variants)
    return dict(allocated=18, new_calls=0, judges=tables)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2, sort_keys=True))
