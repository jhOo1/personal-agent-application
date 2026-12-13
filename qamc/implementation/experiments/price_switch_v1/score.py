"""Audit both price schedules and separate shared and individually allocated choices."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from switch import HERE, ORIGINAL, NEW, grid, unique_minimum
import analyze_grid as old

TIED = HERE.parent / "scope_grid_v1" / "decisions.json"
UNIQUE = HERE / "unique.json"


def load():
    assert sha256(TIED.read_bytes().replace(b'\r\n', b'\n')).hexdigest() == (
        "89ffc8093ca9d1fb5ddfbb2cb7c39bab2ac831032f8e229f564f1feae0096b5d")
    for name, path, builder, key in (("tied", TIED, grid.verify, ORIGINAL),
                                     ("unique", UNIQUE, unique_minimum, NEW)):
        dataset = builder()
        assert grid.digest(dataset) == key
        with patch.object(old, "verify", builder):
            rows = old.validate(path)
        assert len(rows) == len(dataset) == 32
        pairs = []
        for i in range(0, len(rows), 2):
            gold = [g["winner"] for _, g in dataset[i:i+2]]
            assert (len(set(gold)) == 1) == (name == "unique")
            vals = {k: [r["arms"][k]["choice"] for r in rows[i:i+2]] for k in old.ARMS}
            assert vals["empty"][0] == vals["empty"][1]
            assert all(v is None or v in range(4) for vs in vals.values() for v in vs)
            pairs.append(dict(gold=gold, choices=vals))
        yield name, pairs


def magnitudes(gold, empty, recorded):
    ys = {empty, *recorded}
    baseline = gold.count(empty)
    shared = max(gold.count(y) for y in ys)
    personal = sum(y in ys for y in gold)
    assert baseline <= shared <= personal
    return baseline, shared, personal


def readout(pairs, arm):
    n = Counter()
    passes = []
    for p in pairs:
        gold, d = p["gold"], p["choices"]
        empty, choices = d["empty"][0], d[arm]
        right = [g == choice for g, choice in zip(gold, choices)]
        passes.append(all(right))
        n["correct"] += sum(right)
        n["paired"] += all(right)
        n["invalid"] += choices.count(None)
        n["keys_in_outputs"] += set(gold) <= set(choices)
        n["misallocation"] += set(gold) <= set(choices) and not all(right)
        n["valid_empty"] += empty is not None
        n["valid_paired"] += empty is not None and all(right)
        for side in range(2):
            g = gold[side]
            gain = right[side] and g != empty
            n["gains"] += gain
            n["shared_gains"] += gain and g == gold[1-side]
            n["gains_valid"] += gain and empty is not None
            n["shared_valid"] += gain and g == gold[1-side] and empty is not None
            n["losses"] += g == empty and not right[side]
        for k, ys in (("all", choices), ("first", choices[:1]), ("second", choices[1:])):
            for code, count in zip("BSP", magnitudes(gold, empty, ys)):
                n[k + code] += count
                if empty is not None:
                    n["valid_" + k + code] += count
    assert n["keys_in_outputs"] == n["paired"] + n["misallocation"]
    assert n["correct"] == n["allB"] + n["gains"] - n["losses"]
    return dict(n), passes


def report():
    cells = dict(load())
    valid = [all(cells[s][i]["choices"]["empty"][0] is not None for s in cells)
             for i in range(16)]
    out, wins = {}, {}
    for arm in old.ARMS:
        out[arm] = {}
        indicators = []
        for stage in cells:
            stats, success = readout(cells[stage], arm)
            out[arm][stage] = stats
            indicators.append(success)
        wins[arm] = [a and b for a, b in zip(*indicators)]
        out[arm]["both_prices"] = sum(wins[arm])
        out[arm]["both_valid"] = sum(w and ok for w, ok in zip(wins[arm], valid))
        out[arm]["valid_menus"] = sum(valid)
    for arm in old.ARMS:
        out[arm]["compiled_wins_losses_p"] = old.contrasts(wins["compiled"], wins[arm])
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O.")
    print(json.dumps(report(), indent=2))
