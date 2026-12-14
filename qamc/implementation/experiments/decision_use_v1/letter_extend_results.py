"""Assignment-clustered score differences on the two brevity profiles."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
from random import Random

from confirmation_results import HERE, SEED, DRAWS, require
from local_scope_results import quantiles

LOCK = "bcd79618cfb442ba35b689150d882bced032a7c2facf197bbfc1e622feb659be"
ARMS = ("v41", "edit", "brief", "together")
FIELDS = ("joint", "full", "completeness", "brevity", "emphasis", "tone", "applied", "misuse")


def paired(rows, a, b, field):
    by_task = defaultdict(int)
    diffs = []
    for row in rows:
        d = row[a][field] - row[b][field]
        diffs.append(d)
        by_task[row["assignment"]] += d
    # Joint is binary and each cluster contains both profiles.
    totals = list(by_task.values())
    require(len(diffs) == 2 * len(totals), "Partial cluster")
    rng = Random(SEED)
    boot = [100 * sum(rng.choices(totals, k=len(totals))) / len(diffs) for _ in range(DRAWS)]
    # Exact two-sided paired randomization under exchangeability within request.
    dist = Counter({0: 1})
    for count in totals:
        new = Counter()
        for total, n in dist.items():
            new[total + count] += n
            new[total - count] += n
        dist = new
    p = sum(n for count, n in dist.items() if abs(count) >= abs(sum(totals))) / sum(dist.values())
    return dict(wins=diffs.count(1), losses=diffs.count(-1), pp=round(100 * sum(diffs) / len(rows), 4),
                by_request=dict(better=sum(t > 0 for t in totals), worse=sum(t < 0 for t in totals)),
                ci_pp=quantiles(boot), p_unadjusted=p)


def summarize(rows):
    return {arm: {k: sum(r[arm].get(k, 0) for r in rows) for k in FIELDS} for arm in ARMS}


def validate(rows):
    pilot = json.loads((HERE / "joint_edit.json").read_bytes())["cases"]
    ids = {r["i"] for r in rows}
    require(len(rows) == len(ids) == 62 and not ids.intersection(r["i"] for r in pilot), "Pilot overlap")
    require({(r["assignment"], r["profile"]) for r in rows} ==
            {(q, p) for q in range(31) for p in range(2)}, "Pairing")
    for r in rows:
        for a in ARMS:
            record = r[a]
            signals = [record[k] for k in ("brevity", "emphasis", "tone") if k in record]
            require(len(signals) == 2 + r["profile"] and sum(signals) == record["applied"],
                    "Applicability drift")
            require(all(v in (0, 1) for v in signals) and record["misuse"] in range(6 - len(signals)),
                    "Invalid attribute count")
            require(record["full"] == (record["completeness"] == 5), "Invalid content flag")
            require(record["joint"] == int(all(signals) and not record["misuse"] and record["full"]),
                    "Joint drift")


def report(data):
    require(data["version"] == LOCK, "Changed intervention")
    rows = data["cases"]
    validate(rows)
    pairs = {a: paired(rows, "together", a, "joint") for a in ARMS[:-1]}
    totals = summarize(rows)
    profiles = {name: summarize([r for r in rows if r["profile"] == p])
                for p, name in enumerate(("short_simple", "concise_courteous"))}
    all_pass = (pairs["brief"]["ci_pp"][0] > 0 and all(pairs[a]["pp"] > 0 for a in ARMS[:-1])
                and totals["together"]["full"] >= totals["v41"]["full"]
                and totals["together"]["misuse"] <= totals["v41"]["misuse"])
    return dict(totals=totals, profiles=profiles, paired=pairs, advance=all_pass,
                clusters=31, n=62, resamples=DRAWS, seed=SEED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(result == json.loads(args.check.read_bytes()), "Score difference")
    print(json.dumps(result, indent=2))
