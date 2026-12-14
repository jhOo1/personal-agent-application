"""Paired retest, resampling all versions of a question together."""
from collections import defaultdict
import argparse
import json
from pathlib import Path
from random import Random

from confirmation_results import HERE, DRAWS, SEED, require
from local_scope_results import quantiles

LOCK = "fb24bb023dd8a79a8ebfb230d61f2939313fb3ed3718e5d9726f4a7b82a9659c"
ARMS = ("v41", "empty", "support")
FIELDS = ("Micro", "Macro", "Judge", "FB", "UPB", "RII", "LF", "VG")


def paired(rows, control):
    groups = defaultdict(list)
    for row in rows:
        groups[row["question"]].append(row)
    metrics = {}
    for key in ("Macro", "Micro", "UPB", "Judge"):
        values = [[(r["scores"]["support"][key] - r["scores"][control][key],
                    r["positions"] if key == "Micro" else 1) for r in group]
                  for _, group in sorted(groups.items())]
        totals = [(sum(i for i, _ in v), sum(n for _, n in v)) for v in values]
        acc = key in ("Macro", "Micro")
        def delta(sample):
            return (100 if acc else 1) * sum(i for i, _ in sample) / sum(n for _, n in sample)
        rng = Random(SEED)
        interval = quantiles([delta(rng.choices(totals, k=len(totals))) for _ in range(DRAWS)])
        oriented = [(1 if acc else -1) * i for v in values for i, _ in v]
        metrics[key] = dict(delta=round(delta(totals), 4), ci=interval, better=sum(v > 0 for v in oriented),
                            worse=sum(v < 0 for v in oriented))
    return metrics


def describe(rows):
    return dict(n=len(rows), positions=sum(r["positions"] for r in rows),
                visible=sum(r["edges"] > 0 for r in rows),
                totals={a: {k: sum(r["scores"][a][k] for r in rows) for k in FIELDS} for a in ARMS})


def report(ledger):
    require(ledger["version"] == LOCK, "Unexpected implementation")
    rows = ledger["rows"]
    earlier = json.loads((HERE / "screen.json").read_bytes())["advice_cases"]
    require(len(rows) == 52 and {r["label"]: r["positions"] for r in rows} ==
            {r["label"]: r["positions"] for r in earlier}, "Changed assignment")
    require(set(r["question"] for r in rows) == set(range(20)), "Wrong clustering")
    for row in rows:
        require(row["edges"] >= 0 and set(row["scores"]) == set(ARMS), "Incomplete")
        if not row["edges"]:
            require(row["scores"]["empty"] == row["scores"]["support"], "Unpaired repeat")
        for v in row["scores"].values():
            require(set(v) == set(FIELDS) and all(type(s) is int for s in v.values())
                    and 0 <= v["Micro"] <= row["positions"] and v["Macro"] in (0, 1)
                    and all(v[f] in range(6) for f in FIELDS[2:]), "Score bounds")
    splits = {part: describe([r for r in rows if part in r["label"].split("-")])
              for part in ("explicit", "implicit", "single", "multi")}
    comparisons = {a: paired(rows, a) for a in ARMS[:-1]}
    return dict(all=describe(rows), splits=splits, versus=comparisons, questions=20, draws=DRAWS, seed=SEED)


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
    print(stats["all"], stats["versus"])
