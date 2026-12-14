"""Assemble disjoint presentations, never averaged panel percentages, for the paired check."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

from confirmation_results import DRAWS, SEED, require
from support_results import load
from advice_retest_results import FIELDS, paired
from exception_results import validate

LOCK = "bf6e37efc86fb314333b637b2c754a623e726aa51cfe19c72b69cda31c5bc4d8"
ROSTER = "6baf01cf19c19447b7b8450e88dc85e738af7ad46b0451baea743c062f0f7705"
WAVES = {"advice_retest": 52, "frontier": 96, "exception": 334, "completion": 118}
ARMS = ("v41", "one_record")


def reconstruct(data):
    roster = data["roster"]
    raw = json.dumps(roster, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    require(data["version"] == LOCK and sha256(raw).hexdigest() == ROSTER, "Different roster or version")
    require(Counter(w for w,_,_ in roster.values()) == WAVES, "Wrong wave allocation")
    inherited = {k: load(k)["rows"] for k in ("advice_retest", "frontier")}
    inherited["exception"] = validate(load("exception"))
    prior, masks = {}, load("exception_development")
    for wave, wave_rows in inherited.items():
        require(set(r["label"] for r in wave_rows) == {l for l,v in roster.items() if v[0] == wave},
                "Unmatched inherited results")
        for r in wave_rows:
            prior[r["label"]] = r
    require(set(data["new"]) == {l for l, v in roster.items() if v[0] == "completion"}, "Partial batch")
    rows = []
    for label, (wave, q, n) in sorted(roster.items()):
        require((n == 1) == ("single" in label.split("-")), "Incorrect history size")
        if wave == "completion":
            entry = data["new"][label]
            scores = entry["scores"]
            changed = entry["changed"]
            require(type(entry["denied"]) is bool and type(changed) is bool and
                    (not changed or entry["denied"]), "Bad switch")
        else:
            old = prior[label]
            require(old["positions"] == n, "Mismatched position count")
            if wave == "exception":
                scores = {a:old["scores"][a] for a in ARMS}
                changed = bool(old["groups"]["one_record"])
            else:
                mask = masks[wave][label]
                changed = n == 1 and mask["denied"] and mask["sources"] == 1
                scores = dict(v41=old["scores"]["v41"],
                              one_record=old["scores"]["support" if changed else "v41"])
        require(set(scores) == set(ARMS) and (not changed or n == 1) and
                (changed or scores["one_record"] == scores["v41"]), "Unexpected intervention")
        for metrics in scores.values():
            require(set(metrics) == set(FIELDS) and all(type(v) is int for v in metrics.values())
                    and 0 <= metrics["Micro"] <= n and metrics["Macro"] in (0, 1)
                    and all(metrics[k] in range(6) for k in FIELDS[2:]), "Invalid grade")
        rows.append(dict(question=q, label=label, wave=wave, positions=n, scores=scores, changed=changed))
    require(len(rows) == 600 and len({r["question"] for r in rows}) == 185 and
            sum(r["positions"] for r in rows) == 1906, "Wrong release")
    return rows


def describe(rows):
    totals = {a: {f:sum(r["scores"][a][f] for r in rows) for f in FIELDS} for a in ARMS}
    n, positions = len(rows), sum(r["positions"] for r in rows)
    means = {a: {k: round(v * (100 if k in FIELDS[:2] else 1) / (positions if k == "Micro" else n), 4)
                 for k,v in metrics.items()} for a,metrics in totals.items()}
    exact = [r["scores"]["one_record"]["Macro"] - r["scores"]["v41"]["Macro"] for r in rows]
    return dict(n=n, positions=positions, questions=len({r["question"] for r in rows}),
                switched=sum(r["changed"] for r in rows), wins=exact.count(1), losses=exact.count(-1),
                totals=totals, means=means)


def compare(rows):
    comparisons = [dict(r, scores=dict(support=r["scores"]["one_record"], v41=r["scores"]["v41"]))
                   for r in rows]
    return paired(comparisons, "v41")


def report(data):
    rows = reconstruct(data)
    waves = {k: describe([r for r in rows if r["wave"] == k]) for k in WAVES}
    by = {k: describe([r for r in rows if k in r["label"].split("-")])
          for k in ("explicit","implicit","single","multi")}
    cross = {k: describe([r for r in rows if r["label"].startswith(k + "-")])
             for k in ("explicit-single", "implicit-single", "explicit-multi", "implicit-multi")}
    require(all(s["n"] == 150 for s in cross.values()), "Split drift")
    return dict(all=describe(rows), waves=waves, by=by, cross=cross, paired=compare(rows),
                secondary=compare([r for r in rows if r["wave"] == "exception"]), draws=DRAWS, seed=SEED)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    print(stats["all"], stats["paired"])
