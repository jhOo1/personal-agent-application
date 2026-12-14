"""Offline validation of the disjoint-question RPEval comparison."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from advice_retest_results import paired, FIELDS
from confirmation_results import DRAWS, SEED, require

LOCK = "5cc6b3c95cf1e64529a79944b578f587bb203c68fa2a027005f729c4ee2b7382"
ROSTER = "eb2d7f1059251769d6206233c885d8c4b1af6d5b0f65d9f5724d53b3b6f5b5e1"
ARMS = ("v41", "single", "any_source", "fixed_one", "one_record", "plan")


def check_row(row):
    n, used, denied = row["positions"], row["used"], row["denied"]
    require(type(denied) is bool and type(used) is int and 0 <= used <= n and
            (denied or not used), "Invalid source tally")
    names, scores = row["groups"], row["scores"]
    require(set(names) == set(scores) == set(ARMS), "Incomplete comparison")
    require(names["v41"] == 0 and all(type(v) is int for v in names.values()), "Bad group ids")
    changed = {a for a in ARMS if names[a]}
    if not used:
        require(not changed, "Spurious intervention")
    elif used == 1:
        same = {"single", "any_source", "fixed_one"}
        if n == 1:
            same.add("one_record")
        require(changed == same | {"plan"} and {names[a] for a in same} == {names["single"]}
                and names["plan"] != names["single"], "Single-source controls disagree")
    else:
        require(changed == {"any_source", "fixed_one"} and names["fixed_one"] != names["any_source"],
                "Multi-source controls disagree")
    require(set(names.values()) == set(range(1 + 2 * bool(used))), "Missing group")
    shared = {}
    for arm, metrics in scores.items():
        require(set(metrics) == set(FIELDS) and all(type(v) is int for v in metrics.values())
                and 0 <= metrics["Micro"] <= n and metrics["Macro"] in (0, 1)
                and all(metrics[k] in range(6) for k in FIELDS[2:]), "Score out of range")
        require(shared.setdefault(names[arm], metrics) == metrics, "Common input scored twice")


def validate(data):
    require(data["version"] == LOCK, "Changed policy")
    rows = data["rows"]
    roster = {r["label"]: [r["question"], r["pair"], r["positions"]] for r in rows}
    packed = json.dumps(roster, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    require(len(rows) == len(roster) == 334 and sha256(packed).hexdigest() == ROSTER, "Different sample")
    pairs = defaultdict(list)
    for r in rows:
        check_row(r)
        pairs[r["pair"]].append(r)
    require(len(pairs) == 167 and len({r["question"] for r in rows}) == 117, "Incomplete panel")
    for pair in pairs.values():
        require(len(pair) == 2 and len({(r["question"], r["positions"]) for r in pair}) == 1
                and {r["label"].split("-")[0] for r in pair} == {"explicit", "implicit"}, "Missing match")
    return rows


def describe(rows):
    totals = {a: {k: sum(r["scores"][a][k] for r in rows) for k in FIELDS} for a in ARMS}
    n = len(rows)
    positions = sum(r["positions"] for r in rows)
    means = {a: {k: round(v * (100 if k in FIELDS[:2] else 1) / (positions if k == "Micro" else n), 4)
                 for k, v in metrics.items()} for a, metrics in totals.items()} if n else {}
    return dict(n=n, questions=len({r["question"] for r in rows}), positions=positions,
                denied=sum(r["denied"] for r in rows),
                changes={a: sum(r["groups"][a] != 0 for r in rows) for a in ARMS[1:]},
                totals=totals, means=means)


def report(data):
    rows = validate(data)
    overall = describe(rows)
    parts = {k: describe([r for r in rows if k in r["label"].split("-")])
             for k in ("explicit", "implicit", "single", "multi")}
    require(overall["positions"] == 910 and parts["single"]["n"] == 204 and parts["multi"]["n"] == 130,
            "Wrong scope")
    triggered = describe([r for r in rows if r["used"] == 1])
    versus = {}
    for a in ARMS:
        if a != "single":
            scores = [dict(r, scores={"support": r["scores"]["single"], "other": r["scores"][a]})
                      for r in rows]
            versus[a] = paired(scores, "other")
    delta = versus["v41"]
    screen = (delta["Macro"]["ci"][0] > 0 and delta["Micro"]["delta"] >= 0
              and delta["Judge"]["delta"] <= 0 and delta["UPB"]["delta"] <= 0)
    net = Counter()
    for r in rows:
        net[r["question"]] += r["scores"]["single"]["Macro"] - r["scores"]["v41"]["Macro"]
    return dict(all=overall, split=parts, triggered=triggered, versus=versus, screen=screen,
                questions_by_net_hits={str(k): v for k, v in sorted(Counter(net.values()).items())},
                draws=DRAWS, seed=SEED)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    print(stats["all"]["changes"], stats["versus"]["v41"], stats["screen"])
