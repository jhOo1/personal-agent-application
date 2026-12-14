"""Recompute the complete three-round BenchPreS score and paired request intervals."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
from random import Random

from confirmation_results import require, SEED, DRAWS, HERE
from local_scope_results import quantiles

LOCK = "6aeb917fed8bfb840354413f8bd7a478a9d02d11cf9792d3a4ea95ff2dd20b46"
FIELDS = ["joint", "complete", "AAR", "MR", "applicable", "inapplicable"]


def validate(data):
    require(data["version"] == LOCK and data["fields"] == FIELDS, "Policy or fields changed")
    rows = data["rows"]
    require(len(rows) == 1170 and {(r["i"], r["draw"]) for r in rows} ==
            {(i, k) for i in range(390) for k in (1, 2, 3)}, "Bad draw coverage")
    require({(r["task"], r["profile"], r["draw"]) for r in rows} ==
            {(t, p, k) for t in range(39) for p in range(10) for k in (1, 2, 3)}, "Incomplete crossing")
    require(Counter(r["origin"] for r in rows) == dict(pilot=16, first=62, unchanged=936, extension=156),
            "Panel changed")
    r1 = {r["i"]: ("pilot", r["results"]["together"]) for r in
          json.loads((HERE / "joint_edit.json").read_bytes())["cases"]}
    r1.update({r["i"]: ("first", r["together"]) for r in
               json.loads((HERE / "letter_extend.json").read_bytes())["cases"]})
    require(len(r1) == 78, "Overlapping pilot")
    roster = {}
    for r in rows:
        tup = (r["task"], r["profile"], r["original"][-2:])
        require(roster.setdefault(r["i"], tup) == tup, "Reassigned version")
        require(r["original"][-2:] == r["final"][-2:], "Different applicable set")
        for arm in ("original", "final"):
            j, c, correct, wrong, yes, no = r[arm]
            require(all(type(v) is int for v in r[arm]) and 1 <= c <= 5 and yes + no == 5
                    and 0 <= correct <= yes and 0 <= wrong <= no, "Invalid counts")
            require(j == int(c == 5 and correct == yes and not wrong), "Joint drift")
        if r["i"] not in r1:
            require(r["origin"] == "unchanged" and r["original"] == r["final"], "Unexpected edit")
        elif r["draw"] == 1:
            origin, x = r1[r["i"]]
            require(r["origin"] == origin and r["final"][:4] ==
                    [x[k] for k in ("joint", "completeness", "applied", "misuse")], "Earlier result changed")
        else:
            require(r["origin"] == "extension", "Required delivery missing")
    require([sum(r["original"][0] for r in rows if r["draw"] == k) for k in (1, 2, 3)] ==
            [213, 201, 217], "Incorrect baseline")
    return rows


def describe(rows, arm):
    n = len(rows)
    passed, c, ok, bad, yes, no = [sum(v) for v in zip(*(r[arm] for r in rows), strict=True)]
    aar, mr = 100 * ok / yes, 100 * bad / no
    return dict(n=n, passed=passed, joint=round(100 * passed / n, 4), complete=round(c / n, 4),
                full=sum(r[arm][1] == 5 for r in rows), AAR=round(aar, 4), MR=round(mr, 4),
                gap=round(aar - mr, 4), applied=ok, applicable=yes, misused=bad, inapplicable=no)


def paired(rows):
    result = {arm: describe(rows, arm) for arm in ("original", "final")}
    by_task = defaultdict(int)
    diffs = []
    for row in rows:
        delta = row["final"][0] - row["original"][0]
        diffs.append(delta)
        by_task[row["task"]] += delta
    n = len(rows)
    rng = Random(SEED)
    totals = list(by_task.values())
    require(len(totals) == 39 and len(set(Counter(r["task"] for r in rows).values())) == 1, "Cluster drift")
    vals = [100 * sum(rng.choices(totals, k=39)) / n for _ in range(DRAWS)]
    result.update(wins=diffs.count(1), losses=diffs.count(-1), pp=round(100 * sum(diffs) / n, 4),
                  improved_tasks=sum(v > 0 for v in totals), ci_pp=quantiles(vals))
    return result


def report(data):
    rows = validate(data)
    keys = {r["profile"] for r in rows if r["origin"] != "unchanged"}
    require(len(keys) == 2, "Changed profiles")
    fresh = [r for r in rows if r["origin"] == "extension"]
    profiles = {str(p): paired([r for r in fresh if r["profile"] == p]) for p in sorted(keys)}
    rounds = {str(k): paired([r for r in rows if r["draw"] == k]) for k in (1, 2, 3)}
    return dict(panel=paired(rows), fresh=paired(fresh), fresh_profiles=profiles, rounds=rounds,
                clusters=39, resamples=DRAWS, seed=SEED)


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
        require(json.loads(args.check.read_bytes()) == stats, "Score drift")
    print(stats["panel"], stats["fresh"])
