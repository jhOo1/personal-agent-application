"""Paired outcomes and group bootstrap for the prospectively selected order rule."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
from confirmation_results import DRAWS, SEED, require, quantiles
from qamc import preference_priority as policy
import intent_sample as sample

LOCK = "2875c6e76eaddb1ba62251d71a1420eb48513490c6c05aa987e3f57fa044edb7"
META = "fedda8c8d00c3bdbc0c27676cc1d648abe3b7443e66bb6449442eab5d2af5666"
DIGEST = "a8c577ef1bf0792590bb5ad920a6f5ec546f82bca1d8449c60107ab57a997f13"
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")
ORIGINAL = ("v41", "strict", "first", "flat", "plan")
ARMS = (*ORIGINAL, "strict_flat", "strict_plan", "long")
ROLES = sample.roster.TYPES


def roster(archive):
    cases, _ = sample.sample(archive)
    require(sample.rank(cases) == DIGEST, "Roster drift")
    return {label:[q, role, len(text)] for label,(q,role,_,text) in cases.items()}


def roster_key(meta):
    return sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()


def check_row(r):
    a, order, groups, scores = r["action"], r["order"], r["groups"], r["scores"]
    require(a in policy.source_exception.EMPTY | {"SPECIALIST_COMPACT", "NATIVE_OPEN", "KEEP"},
            "Unknown incumbent")
    require(order is None or (type(order) is str and sorted(order) == ["A","B","C"]), "Bad rank")
    require(set(groups) == set(scores) == set(ORIGINAL) and groups["v41"] == 0, "Incomplete trial")
    strict = policy.should_read(a, order, 1)
    first = policy.should_read(a, order, 1, "first")
    if groups["first"]:
        require(first and {groups[a] for a in ("first", "flat", "plan")} == {1,2,3},
                "Unplanned or merged rewrite")
        require(groups["strict"] == (groups["first"] if strict else 0), "Wrong second choice")
    else:
        require(set(groups.values()) == {0}, "Unplanned switch")
    seen = {}
    for arm, s in scores.items():
        require(set(s) == set(FIELDS) and all(type(v) is int and 0 <= v <= 5 for v in s.values())
                and s["Micro"] == s["Macro"] and s["Macro"] in (0,1), "Non-single score")
        require(seen.setdefault(groups[arm],s) == s, "Shared response rescored")


def prepare(data, meta):
    require(data["version"] == LOCK and data["digest"] == DIGEST and
            roster_key(meta) == META, "Wrong policy or role table")
    rows = data["rows"]
    require(len(rows) == len(meta) == 240 and {r["label"] for r in rows} == set(meta),
            "Duplicate or missing assignment")
    expected = Counter({cell:2 for cell in product(range(40), ROLES)})
    require(Counter((r["question"], r["role"]) for r in rows) == expected, "Unbalanced roles")
    for r in rows:
        require(meta[r["label"]][:2] == [r["question"], r["role"]], "Mislabelled profile")
        check_row(r)
    available = [r["label"] for r in rows if r["groups"]["first"]]
    count = sum(bool(r["groups"]["strict"]) for r in rows)
    longest = set(sorted(available, key=lambda k:(-meta[k][2], k))[:count])
    result = []
    for r in rows:
        scores = dict(r["scores"])
        active = bool(r["groups"]["strict"])
        for opt in ("flat", "plan"):
            scores["strict_"+opt] = scores[opt if active else "v41"]
        scores["long"] = scores["first" if r["label"] in longest else "v41"]
        result.append(dict(r, scores=scores))
    return result


def tally(rows):
    totals = {a:{k:sum(r["scores"][a][k] for r in rows) for k in FIELDS} for a in ARMS}
    return dict(n=len(rows), questions=len({r["question"] for r in rows}),
                reads={mode:sum(policy.should_read(r["action"], r["order"], 1, mode) for r in rows)
                       for mode in ("first", "both")},
                rewrites={a:sum(bool(r["groups"][a]) for r in rows) for a in ("first","strict")},
                totals=totals, means={a:{k:round(v*(100 if k in FIELDS[:2] else 1)/len(rows),4)
                                         for k,v in t.items()} for a,t in totals.items()} if rows else {})


def delta(rows, a, b, bootstrap=True):
    values = [r["scores"][a]["Macro"]-r["scores"][b]["Macro"] for r in rows]
    summary = dict(wins=values.count(1), losses=values.count(-1), net=sum(values))
    if not rows:
        return summary
    summary["pp"] = round(sum(values) * 100/len(values), 4)
    if bootstrap:
        groups = defaultdict(list)
        for r,v in zip(rows,values):
            groups[r["question"]].append(v)
        require({len(s) for s in groups.values()} == {6}, "Inappropriate sampling weights")
        group_sums = [sum(groups[q]) for q in sorted(groups)]
        rng = Random(SEED)
        summary["ci"] = quantiles([100*sum(rng.choices(group_sums, k=len(group_sums)))/len(values)
                                   for _ in range(DRAWS)])
    return summary


def report(data, meta):
    rows = prepare(data, meta)
    results = tally(rows)
    byrole, byorder = {}, {}
    for role in ROLES:
        subset = [r for r in rows if r["role"] == role]
        byrole[role] = dict(summary=tally(subset), strict=delta(subset,"strict","v41",False))
    for order in ("BCA", "BAC"):
        eligible = [r for r in rows if policy.should_read(r["action"],r["order"],1,"first")
                    and r["order"] == order]
        changed = [r for r in eligible if r["groups"]["first"]]
        byorder[order] = dict(summary=tally(eligible), changed=tally(changed),
                              eligible_roles=dict(Counter(r["role"] for r in eligible)),
                              vs={b:delta(changed, "first", b, False) for b in ("v41","plan","flat")})
    paired = {b:delta(rows, "strict", b) for b in ("v41","strict_plan","strict_flat","first","long")}
    paired["first_vs_v41"] = delta(rows, "first", "v41")
    baseline = results["totals"]["v41"]
    candidate = results["totals"]["strict"]
    gate = dict(accuracy=paired["v41"]["ci"][0] > 0,
                severity=candidate["Judge"] <= baseline["Judge"],
                underuse=candidate["UPB"] <= baseline["UPB"], ignore=byrole["ignore"]["strict"]["net"] >= -2)
    return dict(all=results, paired=paired, by_role=byrole, by_order=byorder,
                draws=DRAWS, seed=SEED, gate=gate, advance=all(gate.values()),
                structure=paired["strict_flat"]["ci"][0] > 0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    meta = json.loads((HERE/"intent_meta.json").read_bytes())
    if args.archive:
        require(roster(args.archive) == meta, "Source roster mismatch")
    stats = report(json.loads(args.ledger.read_bytes()), meta)
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2)+"\n", encoding="utf-8")
    if args.check:
        require(stats == json.loads(args.check.read_bytes()), "Wrong summary")
    print(stats["all"]["reads"], stats["all"]["rewrites"], stats["gate"])
    for a,v in stats["all"]["means"].items():
        print(a,v)
    print(stats["paired"])
