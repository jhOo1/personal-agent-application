"""Test the predicted cost of omission with fixed generation and grading."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import require, SEED, DRAWS, quantiles
from intent_results import prepare, policy
from priority_check import distribution, quantile
from support_results import load
from within_question import change

LOCK = "f093d84133ad7cebdeac8d4bea737008f05e9082f7093616dc7d039f74d79b8a"
DIGEST = "b0152eb16f3fd23087eea1a50f37493f85cb379e7e638d430c0035fc9fd65911"


def allocation(values, mask, k):
    require(0 <= k <= len(values) and mask <= values.keys(), "Invalid quota")
    if len(mask) < k:
        offset = sum(values[i] for i in mask)
        free = values.keys() - mask
        k -= len(mask)
    else:
        offset, free = 0, mask
    mass = distribution(Counter(values[i] for i in free), k)
    return dict(net=round(offset+sum(x*m for x,m in mass.items())/sum(mass.values()), 5),
                central95=[offset+quantile(mass, q) for q in (Fraction(1,40), Fraction(39,40))])


def summarize(rows, mask):
    scores = Counter()
    changes, by_role, net = Counter(), {}, Counter()
    writes = 0
    for r in rows:
        use = r["label"] in mask
        outcome = r["scores"]["first" if use else "v41"]
        gain = outcome["Macro"] - r["scores"]["v41"]["Macro"]
        net[r["question"]] += gain
        changes[gain] += 1
        writes += int(use and r["groups"]["first"] != 0)
        scores.update(outcome)
        role = by_role.setdefault(r["role"], dict(n=0, correct=0, gains=0, losses=0))
        role["n"] += 1
        role["correct"] += outcome["Macro"]
        role["gains"] += int(gain == 1)
        role["losses"] += int(gain == -1)
    require(len(net) == 40 and len(by_role) == 3 and all(v["n"] == 80 for v in by_role.values()),
            "Wrong role distribution")
    return (dict(reads=len(mask), writes=writes, gains=changes[1], losses=changes[-1],
                 correct=scores["Macro"], roles=by_role,
                 averages={k:round(scores[k]/len(rows), 5) for k in ("Judge","UPB","FB")}), net)


def interval(x, y):
    diffs = [x[k]-y[k] for k in sorted(x)]
    rng = Random(SEED)
    return dict(pp=round(sum(diffs)*100/240, 4),
                ci=quantiles([100*sum(rng.choices(diffs, k=40))/240 for _ in range(DRAWS)]))


def report(data, sensitivity=None):
    rows = prepare(load("intent"), load("intent_meta"))
    eligible = {r["label"]:change(r) for r in rows
                if policy.should_read(r["action"], r["order"], 1, "first")}
    order = {r["label"] for r in rows if policy.should_read(r["action"], r["order"], 1)}
    require(set(data) == {"version", "inputs", "rows"} and data["version"] == LOCK and
            data["inputs"] == DIGEST and len(eligible) == 108 and len(order) == 20 and
            data["rows"].keys() == eligible.keys() and all(v is None or type(v) is bool
            for v in data["rows"].values()), "Incorrect screen")
    probe = {k for k, v in data["rows"].items() if v is True}
    masks = dict(original=set(), order=order, probe=probe, broad=set(eligible),
                 both=order & probe, either=order | probe, order_only=order-probe, probe_only=probe-order)
    if sensitivity is not None:
        fixed = set(sensitivity["recovered"])
        require(len(sensitivity["recovered"]) == len(fixed) == sensitivity["counts"]["quotes"] and
                fixed <= {k for k, flag in data["rows"].items() if flag is None} and
                sum(sensitivity["counts"].values()) == len(eligible), "Invalid repair")
        masks["quoted"] = probe | fixed
    outcomes, contributions = {}, {}
    for name, mask in masks.items():
        outcomes[name], contributions[name] = summarize(rows, mask)
        if name in ("order", "probe", "broad", "both", "either", "quoted"):
            outcomes[name]["quota20"] = allocation(eligible, mask, 20)
    require([outcomes[k]["correct"] for k in ("original","order","broad")] == [193,204,199],
            "Changed answers")
    pairs = [(x,"original") for x in ("probe","order","broad","both","either")]
    pairs.extend([("order","probe"), ("order","broad"), ("either","order"), ("both","order")])
    if sensitivity is not None:
        pairs.extend([("quoted","original"), ("order","quoted")])
    return dict(seed=SEED, samples=DRAWS, invalid=list(data["rows"].values()).count(None),
                policies=outcomes, differences={a+"_minus_"+b:interval(contributions[a],contributions[b])
                                               for a,b in pairs})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = report(load("omission"), load("omission_repair"))
    if args.save:
        args.save.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Changed omission result")
    for name, row in result["policies"].items():
        print(name, *(row[k] for k in ("reads", "writes", "gains", "losses", "correct")),
              row.get("quota20", {}))
