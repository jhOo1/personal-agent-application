"""Compare integrated advice changes without estimating levels for ungraded controls."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, SEED, DRAWS
from support_results import load
import unified_results as integrated

LOCK = "43f4c6030bb57667e7f8a8d5a26b9ad3415c3c9d129add90adcc6fe0c0b5eed2"
SOURCE = "qwen3.8-flash-next"
EXTRA = ("glm-5.3-flash", "deepseek-flash")
ARMS = ("v41", "candidate")
prior = integrated.priority.complete
FIELDS = prior.FIELDS


def recover():
    rows, _ = integrated.priority.project(prior.reconstruct(load("profile_completion")),
                                          load("priority"), "both")
    data = load("unified")
    keys = {r["label"] for r in rows if r["wave"] == "advice_retest"}
    integrated.validate(data, keys)
    base, routes = {}, {}
    for row in rows:
        key = row["label"]
        if key in keys:
            new = data["rows"][key]["scores"]
            routes[key] = "general"
        elif row["changed"]:
            new = row["scores"]["one_record"]
            routes[key] = "specialist"
        else:
            require(row["scores"]["v41"] == row["scores"]["one_record"], "Hidden intervention")
            continue
        base[key] = dict(v41=row["scores"]["v41"], candidate=new)
    require(Counter(routes.values()) == dict(general=52, specialist=34), "Wrong trigger counts")
    return rows, base, routes


def validate(scores, n):
    require(set(scores) == set(ARMS), "Incomplete pair")
    for item in scores.values():
        # decode_single keeps finite severity scores throughout [0, 5], including half points.
        require(set(item) == set(FIELDS) and all(type(item[k]) is int for k in ("Micro", "Macro")) and
                0 <= item["Micro"] <= n and item["Macro"] == int(item["Micro"] == n) and
                all(type(item[k]) in (int, float) and 0 <= item[k] <= 5
                    for k in FIELDS if k not in ("Micro", "Macro")),
                "Out-of-range judgment")


def count(values, subset):
    def total(arm):
        return {f: sum(values[k][arm][f] for k in subset) for f in FIELDS}

    steps = Counter(values[k]["candidate"]["Macro"] - values[k]["v41"]["Macro"] for k in subset)
    return dict(n=len(subset), wins=steps[1], losses=steps[-1], net=steps[1] - steps[-1],
                totals={arm: total(arm) for arm in ARMS})


def summarize(rows, values, routes):
    require(set(values) == set(routes), "Missing or additional pair")
    pairs = []
    for row in rows:
        key = row["label"]
        # Compare reads only the difference. Encode unaltered answers with a zero difference.
        zero = dict.fromkeys(FIELDS, 0)
        if key in values:
            validate(values[key], row["positions"])
        pair = values.get(key, dict.fromkeys(ARMS, zero))
        pairs.append(dict(row, scores=dict(v41=pair["v41"], one_record=pair["candidate"])))
    comparison = prior.compare(pairs)
    conditional = count(values, routes)
    require((comparison["Macro"]["better"], comparison["Macro"]["worse"]) ==
            (conditional["wins"], conditional["losses"]), "Different paired transitions")
    by_route = {route: count(values, [k for k, v in routes.items() if v == route])
                for route in sorted(set(routes.values()))}
    return dict(changed=conditional, by_route=by_route, paired=comparison,
                pass_check=comparison["Macro"]["ci"][0] > 0 and comparison["UPB"]["delta"] < 0)


def report(data):
    require(data["version"] == LOCK and set(data["judges"]) == set(EXTRA), "Incorrect roster")
    rows, base, routes = recover()
    values = {SOURCE: base, **data["judges"]}
    summary = {k: summarize(rows, v, routes) for k, v in values.items()}
    check = load("unified_stats")["advice"]["panels"]["retest"]["full"]["paired"]
    require(check == summary[SOURCE]["paired"], "Mismatch with original paired analysis")
    agreement = {}
    for m in EXTRA:
        joint = Counter((base[k][a]["Macro"], values[m][k][a]["Macro"]) for k in base for a in ARMS)
        agreement[m] = {f"{i}{j}": joint[i, j] for i in (0, 1) for j in (0, 1)}
    moves = {k: [v[k]["candidate"]["Macro"] - v[k]["v41"]["Macro"] for v in values.values()]
             for k in base}
    consensus = {name: {key: sum(all(x == d for x in arr) for lab, arr in moves.items()
                                  if name == "both" or routes[lab] == name)
                        for key, d in (("wins", 1), ("losses", -1))}
                 for name in ("general", "specialist", "both")}
    return dict(n=len(rows), positions=sum(r["positions"] for r in rows),
                questions=len({r["question"] for r in rows}),
                changed_questions=len({r["question"] for r in rows if r["label"] in routes}),
                changed_positions=sum(r["positions"] for r in rows if r["label"] in routes),
                judges=summary, seed=SEED, draws=DRAWS, agreement=agreement, consensus=consensus,
                retained=all(summary[m]["pass_check"] for m in EXTRA))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--check", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.check:
        require(stats == json.loads(args.check.read_bytes()), "Changed statistics")
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    for name, v in stats["judges"].items():
        print(name, v["changed"]["net"], v["paired"], flush=True)
    print(stats["consensus"], "Both retain gains", stats["retained"])
