"""Evaluate fixed responses under random sharing and recipient permutation.

Use only the anonymous submitted ledgers. Score tapes are read after each
assignment has been specified. No answer selection or model calls.
"""
from collections import Counter
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
from random import Random
import sys

import score as menus

ROOT = Path(__file__).resolve().parent
PAIR = ROOT / "paired_advice"
if str(PAIR) not in sys.path:
    sys.path.insert(0, str(PAIR))
from limits import _validate
from pools import read as read_advice

ARMS = ("full", "prior", "records", "compiled")
GRADERS = ("GLM", "DeepSeek")


def assignment(base, left, right):
    """Each input is a two-recipient vector. A failed delivery is (0, 0)."""
    b = sum(base)
    a = left[0] + right[1]
    x = left[1] + right[0]
    # Equal choice of whose draft to share and a fair permutation of both
    # drafts give each recipient the same marginal distribution.
    r = (sum(left) + sum(right)) / 2
    assert r == (a + x) / 2
    return {"B": b, "R": r, "A": a, "X": x, "R-B": r-b, "A-R": a-r, "X-B": x-b,
            "left": sum(left), "right": sum(right)}


def advice_point(row, arm, judge, strict=False):
    slots, scores = _validate(row)
    def mark(x):
        return int(x == 2) if strict else (x or 0)/2
    u = [tuple(map(mark, s[judge])) for s in scores] + [(0, 0)]
    left, right = slots[arm]
    return assignment(u[slots["empty"][0]], u[left], u[right])


@lru_cache(maxsize=1)
def samples():
    rng = Random(47024)
    return [rng.choices(range(24), k=24) for _ in range(10_000)]


@lru_cache(maxsize=128)
def interval(column):
    assert len(column) == 24
    sums = sorted(sum(column[i] for i in idx) for idx in samples())
    return [sums[249], sums[9749]]


def summarize(points, bootstrap=True):
    out = {k: sum(p[k] for p in points) for k in points[0]}
    assert out["A"]-out["B"] == out["A-R"]+out["R-B"]
    out["own_vs_swap"] = [sum(p["A"] > p["X"] for p in points),
                           sum(p["A"] == p["X"] for p in points),
                           sum(p["A"] < p["X"] for p in points)]
    if bootstrap:
        out["ci"] = {k: interval(tuple(p[k] for p in points))
                     for k in ("R-B", "A-R", "X-B")}
    return out


def advice(rows, arms=ARMS, strict=False, bootstrap=True):
    assert len(rows) == 24
    return {name: {arm: summarize([advice_point(q, arm, j, strict) for q in rows],
                                 bootstrap)
                   for arm in arms} for j, name in enumerate(GRADERS)}


def prices():
    groups = {}
    for condition, data in menus.load():
        def pair(row, arm):
            def grade(choice):
                return tuple(int(choice == key) for key in row["gold"])
            return assignment(grade(row["choices"]["empty"][0]),
                              *map(grade, row["choices"][arm]))
        groups[condition] = {arm: summarize([pair(q, arm) for q in data], False)
                             for arm in data[0]["choices"]}
    return groups


def check():
    # Exhaust all three-level score matrices. Without any recipient
    # difference in how the two options score, assignment cannot help.
    for u, v, w, z in product((0, .5, 1), repeat=4):
        left, right = (u, v), (w, z)
        normal = assignment((1, .5), left, right)
        reverse = assignment((1, .5), right, left)
        assert normal["R"] == reverse["R"]
        assert normal["A-R"] == -reverse["A-R"]
        assert normal["A"] == reverse["X"]
        if u == v and w == z:
            assert normal["A-R"] == 0

    raw, rows = read_advice()
    first = advice(rows)
    repeat = json.loads((PAIR / "ledger.json").read_bytes())
    for q, rep in zip(rows, repeat, strict=True):
        for j, arm in product(range(2), ("empty", "full", "compiled")):
            assert advice_point(q, arm, j) == advice_point(rep, arm, j)
    again = advice(repeat, ("full2", "compiled2"))
    price = prices()
    for condition, expected in (("unique", (18,31,31,31)), ("tied", (9,14.5,28,1))):
        assert tuple(price[condition]["compiled"][k] for k in ("B","R","A","X")) == expected
    assert all(arm["A-R"] == 0 for arm in price["unique"].values())
    for j, name in enumerate(GRADERS):
        item = first[name]["compiled"]
        assert [item[k] for k in ("B","R","A","X")] == [
            [24.5,30,40,20],[15.5,24,32.5,15.5]][j]
        assert item["ci"]["R-B"] == [[1.75,9],[5.25,12]][j]
        assert item["ci"]["A-R"] == [[7,13],[6.25,10.75]][j]
        assert item["own_vs_swap"] == [[18,6,0],[19,5,0]][j]
        assert [first[name][k]["R"] for k in ARMS] == [
            [32,31.25,29.75,30], [25.5,23.25,24,24]][j]
        assert [again[name]["compiled2"][k] for k in ("R-B","A-R")] == [
            [7,8],[9.75,9.25]][j]
    # Each draft evaluated for the person for whom it was written and
    # for the other person. The two graders must agree on an improvement.
    changes = Counter()
    for q in rows:
        slots, grades = _validate(q)
        b = grades[slots["empty"][0]]
        for who, k in enumerate(slots["compiled"]):
            for label, index in [("intended", who), ("other", 1-who)]:
                diff = [grades[k][j][index]-b[j][index] for j in (0,1)]
                changes[label+" improvement"] += min(diff)>0
                changes[label+" loss"] += max(diff)<0
    assert changes["intended improvement"] == 23 and changes["other improvement"] == 0
    return dict(advice=first, menus=price, rewrites=again, changes=dict(changes),
                whole_reply_parser=advice(raw, bootstrap=False),
                full_credit=advice(rows, strict=True, bootstrap=False))


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
