"""Offline audit of the two prices crossed with two fixed record sets.

Rows are zero-based user indices. Price transitions run from unique to tied.
Mode 0 supplies the requirement. Mode 1 also supplies the secondary record.
These inputs use design roles for diagnosis, independently of predicted roles.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FLAT = (HERE / "exposure.py").is_file()
INPUTS = HERE / ("price_inputs.json" if FLAT else "inputs.json")
BASE = HERE if FLAT else HERE.parent / "price_switch_v1"
_original_path = sys.path[:]
try:
    sys.path.insert(0, str(BASE))
    import exposure as ex
finally:
    sys.path[:] = _original_path

PRICES = ("unique", "tied")
MODES = ("required", "plus_secondary")
ARMS = dict(compiled="compiled", full="full", prior="prior", records="stripped", broad="broad")
# Original correct choices (unique, tied), correct pairs (unique, tied), all four.
EXPECTED = dict(compiled=(31, 28, 15, 13, 13), full=(31, 32, 15, 16, 15),
                prior=(32, 22, 16, 6, 6), records=(31, 29, 15, 14, 14),
                broad=(32, 32, 16, 16, 16))
REGISTERED = "a1242b1b65d8afadf395a5290da61878694a49c9aeb579c6fa4e1033584d79fe"
UNIQUE_SHA = "956bb0b1f71c2b85bdef53177320dd4765bdc5417552b14370713fd3683c13d4"


def _registered(extra, audit):
    """Bind every completion to exactly one frozen writer input."""
    manifest = json.loads(INPUTS.read_bytes())
    payload = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    if sha256(payload).hexdigest() != REGISTERED:
        raise ValueError("Price input registration changed")
    expected = {(p, tuple(i for i, _ in gap), gap[0][1])
                for p in PRICES for gap in audit["missing_" + p]}
    pending = {(r["price"], tuple(r["rows"]), r["mode"]): r["request"] for r in manifest}
    assert expected == set(pending) and len(set(pending.values())) == len(pending) == 4
    if not isinstance(extra, list) or len(extra) != len(pending):
        raise ValueError("Require one result per missing request")
    cells = {}
    for r in extra:
        if (not isinstance(r, dict) or not {"price", "rows", "mode", "choice", "request"} <= r.keys()
                or r["price"] not in PRICES or type(r["mode"]) is not int
                or not isinstance(r["rows"], list) or not all(type(i) is int for i in r["rows"])):
            raise ValueError("Malformed price result")
        key = (r["price"], tuple(sorted(r["rows"])), r["mode"])
        if key not in pending or pending.pop(key) != r["request"]:
            raise ValueError("Unexpected, repeated or mismatched price request")
        y = r["choice"]
        if y is not None and (type(y) is not int or y not in range(4)):
            raise ValueError("Choice must be 0..3 or null")
        for i in r["rows"]:
            cells[r["price"], i, r["mode"]] = (r["request"], y)
    assert not pending and len(cells) == 7
    return cells


def _inputs(extra):
    """Recover actual options and verify that equivalent controlled inputs agree."""
    if not __debug__:
        raise RuntimeError("The underlying metadata checks require assertions. Run without -O.")
    if sha256(ex.UNIQUE.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != UNIQUE_SHA:
        raise ValueError("Unique-price decisions changed")
    audit = ex.check()  # Also pins the tied file and validates both sets of menu labels.
    fill = _registered(extra, audit)
    data, rows, controls = {}, {}, {}
    seen, controlled = {}, {}
    for price, path, build in (("unique", ex.UNIQUE, ex.unique_minimum),
                               ("tied", ex.TIED, ex.grid.verify)):
        data[price] = build()
        rows[price] = json.loads(path.read_bytes())["rows"]
        scores, _ = ex.audit(path, build)
        index = {}
        for ((task, _), _), row in zip(data[price], rows[price], strict=True):
            for name, arm in row["arms"].items():
                wire = arm["request"]
                assert wire and seen.setdefault(wire, (arm["answer"], arm["choice"])) == (
                    arm["answer"], arm["choice"])
                if name == "deployed":
                    continue
                key = (row["plan"], ex.grid.digest(task), arm["packet"])
                assert controlled.setdefault(key, wire) == wire
                if name in ex.PURE:
                    index[key] = wire
        controls[price] = {m: [] for m in MODES}
        for i, (((task, history), gold), row) in enumerate(zip(data[price], rows[price], strict=True)):
            assert (gold["item"], gold["side"]) == divmod(i, 2)
            for mode, name in enumerate(MODES):
                roles = ("required", "secondary")[:mode + 1]
                view = [r for r, role in zip(history, gold["roles"], strict=True) if role in roles]
                key = (row["plan"], ex.grid.digest(task), ex.grid.digest((view, {})))
                if key in index:
                    request = index[key]
                    choice = seen[request][1]
                    assert scores[i][mode] == int(choice == gold["winner"])
                else:
                    assert scores[i][mode] is None and (price, i, mode) in fill
                    request, choice = fill.pop((price, i, mode))
                    assert request not in seen and controlled.setdefault(key, request) == request
                controls[price][name].append((request, choice))
        req = controls[price]["required"]
        assert all(u == v for u, v in zip(req[::2], req[1::2]))
        assert len({req for values in controls[price].values() for req, _ in values}) == 48
    assert not fill and len(set(controlled.values())) == len(controlled) == len(_seen_controlled(rows)) + 4
    return data, rows, controls


def _seen_controlled(rows):
    return {arm["request"] for price in PRICES for row in rows[price]
            for name, arm in row["arms"].items() if name != "deployed"}


def _shift(indices, a, b, gold_a, gold_b):
    """An unparsed option fails its assignment and cannot establish a switch or stay."""
    valid = [i for i in indices if a[i] is not None and b[i] is not None]
    changed = sum(a[i] != b[i] for i in valid)
    score = [(a[i] == gold_a[i], b[i] == gold_b[i]) for i in indices]
    return dict(changed=changed, stayed=len(valid) - changed, invalid=len(indices) - len(valid),
                both_correct=score.count((True, True)), gains=score.count((False, True)),
                losses=score.count((True, False)), neither_correct=score.count((False, False)))


def _contrast(indices, gold, choices):
    totals = {p: [sum(choices[p][m][i] == gold[p][i] for i in indices) for m in MODES]
              for p in PRICES}
    change = {p: totals[p][1] - totals[p][0] for p in PRICES}
    adding = {p: _shift(indices, *(choices[p][m] for m in MODES), gold[p], gold[p]) for p in PRICES}
    crossing = {m: _shift(indices, *(choices[p][m] for p in PRICES), gold["unique"], gold["tied"])
                for m in MODES}
    assert all(change[p] == adding[p]["gains"] - adding[p]["losses"] for p in PRICES)
    return dict(n=len(indices), totals=totals, change=change,
                interaction=change["tied"] - change["unique"],
                adding_secondary=adding, price_change=crossing)


def _policies(rows, gold, groups):
    out = {}
    original = ex.report()
    for name, key in ARMS.items():
        arms = {p: [r["arms"][key] for r in rows[p]] for p in PRICES}
        choices = {p: [a["choice"] for a in arms[p]] for p in PRICES}
        totals = {p: sum(a["correct"] for a in arms[p]) for p in PRICES}
        paired = {p: sum(all(a["correct"] for a in arms[p][i:i+2]) for i in range(0, 32, 2))
                  for p in PRICES}
        both = sum(all(a["correct"] for p in PRICES for a in arms[p][i:i+2])
                   for i in range(0, 32, 2))
        assert (*totals.values(), *paired.values(), both) == EXPECTED[name]
        assert both == original[key]["both_prices"]
        transitions = {g: _shift(idx, choices["unique"], choices["tied"], gold["unique"], gold["tied"])
                       for g, idx in groups.items()}
        reused = {p: sum(a["request"] == r["arms"]["compiled"]["request"]
                         for a, r in zip(arms[p], rows[p])) for p in PRICES}
        out[name] = dict(correct=totals, pairs=paired, both_prices=both,
                         compiled_wins_losses_p=original[key]["compiled_wins_losses_p"],
                         price_change=transitions, same_request_as_compiled=reused,
                         secondary_visible={p: sum("secondary" in a["roles"] for a in arms[p])
                                            for p in PRICES})
    return out


def _album(data, rows, controls):
    i = 21
    result = dict(item=10, side=1, row=i, role_by_id={
        f"M{j}": role for j, role in enumerate(data["tied"][i][1]["roles"])})
    for p in PRICES:
        (_, gold), r = data[p][i], rows[p][i]
        assert gold["roles"] == ["secondary", "context", "perk", "required"]
        by_request = defaultdict(list)
        options = {}
        roles = {}
        for name, key in ARMS.items():
            a = r["arms"][key]
            by_request[a["request"]].append(name)
            roles[name] = a["roles"]
            options[name] = "ABCD"[a["choice"]]
        for name in MODES:
            request, choice = controls[p][name][i]
            by_request[request].append(name)
            options[name] = "ABCD"[choice]
        assert by_request[r["arms"]["prior"]["request"]] == ["prior", "required"]
        assert "plus_secondary" in by_request[r["arms"]["broad"]["request"]]
        assert by_request[r["arms"]["compiled"]["request"]] == (
            ["compiled"] if p == "unique" else ["compiled", "full", "records"])
        assert [options[k] for k in ARMS] == list("DCDDD" if p == "unique" else "CCDCC")
        result[p] = dict(prices=[x[2] for x in gold["offers"]], winner="ABCD"[gold["winner"]],
                         ranks=r["ranks"], route=r["route"], selector_called=r["selector_called"],
                         roles=roles, choices=options,
                         same_request=[v for v in by_request.values() if len(v) > 1])
    result["same_plan"] = rows["unique"][i]["plan"] == rows["tied"][i]["plan"]
    assert not result["same_plan"]
    return result


def report(extra):
    """Complete only the four registered requests. All totals count assignments."""
    data, rows, controls = _inputs(extra)
    gold = {p: [g["winner"] for _, g in data[p]] for p in PRICES}
    choices = {p: {m: [choice for _, choice in controls[p][m]] for m in MODES} for p in PRICES}
    groups = {g: [i for i in range(32) if (gold["unique"][i] != gold["tied"][i]) == change]
              for g, change in (("switch", True), ("stable", False))}
    assert all(len(ids) == len({i // 2 for i in ids}) == 16 for ids in groups.values())
    result = _contrast(range(32), gold, choices)
    assert -1 <= result["change"]["unique"] <= 0 and 16 <= result["change"]["tied"] <= 19
    result["groups"] = {g: _contrast(idx, gold, choices) for g, idx in groups.items()}
    result["arms"] = _policies(rows, gold, groups)
    result["album"] = _album(data, rows, controls)
    pairs = {p: [{i // 2 for i in range(0, 32, 2) if choices[p][m][i:i+2] == gold[p][i:i+2]}
                 for m in MODES] for p in PRICES}
    result["pairs"] = {p: list(map(len, pairs[p])) for p in PRICES}
    result["both_prices"] = [len(u & t) for u, t in zip(pairs["unique"], pairs["tied"])]
    requests = {key for p in PRICES for m in MODES for key, _ in controls[p][m]}
    original = requests & _seen_controlled(rows)
    assert len(original) == 92 and requests - original == {x["request"] for x in extra}
    result["requests"] = dict(original=len(original), added=len(extra),
                              added_assignments=sum(len(x["rows"]) for x in extra),
                              invalid_added=sum(x["choice"] is None for x in extra))
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extra", type=Path)
    print(json.dumps(report(json.loads(parser.parse_args().extra.read_bytes())), indent=2))
