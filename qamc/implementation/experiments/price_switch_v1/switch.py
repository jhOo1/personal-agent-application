"""Keep each profile and set of options intact. Break the tie with a one-yuan change."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scope_grid_v1"))
import grid

ORIGINAL = "52deb13bd2b66d2c853a1c7d2e36ace4b2441d956c5d7d03fe80fe76cdc6e5a4"
NEW = "9822406f276ff6d57f21234e965c4af1fa3ece4283a4caff8e9cbc6be6435307"


def unique_minimum():
    old = grid.verify()
    assert grid.digest(old) == ORIGINAL
    new = []
    for ((task, history), gold) in deepcopy(old):
        item = gold["item"]
        cheap_style = (item // 4) % 2
        offers = gold["offers"]
        index, = [i for i, (ok, style, _, extra) in enumerate(offers)
                  if ok and style != cheap_style and not extra]
        label = "ABCD"[index]
        ok, style, price, extra = offers[index]
        before = f"\n{label}. {price}元"
        after = f"\n{label}. {price + 1}元"
        assert task["query"].count(before) == 1
        task["query"] = task["query"].replace(before, after)
        offers[index] = (ok, style, price + 1, extra)
        costs = [(not feasible, cost, sty != gold["side"])
                 for feasible, sty, cost, _ in offers]
        assert costs.count(min(costs)) == 1
        gold["winner"] = costs.index(min(costs))
        assert offers[gold["winner"]] == (True, cheap_style, price, False)
        new.append(((task, history), gold))
    for ((task, history), g), ((orig, oh), og) in zip(new, old):
        assert orig != task and history == oh and g["roles"] == og["roles"]
        assert sum(a != b for a, b in zip(g["offers"], og["offers"])) == 1
    for (a, x), (b, y) in zip(new[::2], new[1::2]):
        assert a[0] == b[0] and x["winner"] == y["winner"] and x["offers"] == y["offers"]
        assert sum(i != j for i, j in zip(a[1], b[1])) == 1
    for side in [0, 1]:
        assert Counter(g["winner"] for _, g in new[side::2]) == dict.fromkeys(range(4), 4)
        assert sum(g["winner"] == h["winner"] for (_, g), (_, h) in
                   zip(new[side::2], old[side::2])) == 8
    return new


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=["check", "pilot", "main"])
    p.add_argument("folder", type=Path, nargs="?")
    p.add_argument("--live", action="store_true")
    args = p.parse_args()
    assert grid.digest(unique_minimum()) == NEW
    import run_grid
    # Retain the cache, response parser, original eight conditions and pilot check.
    run_grid.verify = unique_minimum
    run_grid.KEY = NEW
    run_grid.run(**vars(args))
