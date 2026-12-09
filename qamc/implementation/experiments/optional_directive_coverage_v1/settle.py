"""Compute method comparisons, source sensitivity, and assigned missingness bounds."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path


ARMS = ("keep", "optional_text")
RPE = ("DetailedJudge", "Figure14Judge")
PERSIST = "PersistNative"


def summarize(rows, track):
    totals, groups = Counter(), Counter()
    severity = {field: Counter() for field in ("OPB", "UPB", "FM")}
    for row in rows:
        n = row["positions"]
        old, new = (row["grades"][track][arm] for arm in ARMS)
        a, b = (r.get("value") for r in (old, new))
        totals["assigned_positions"] += n
        totals["keep_missing"] += a is None
        totals["optional_text_missing"] += b is None
        totals["lower"] += (0 if b is None else b) - (n if a is None else a)
        totals["upper"] += (n if b is None else b) - (0 if a is None else a)
        if a is None or b is None:
            continue
        totals.update(common=1, positions=n, keep=a, optional_text=b,
                      keep_full=int(a == n), optional_text_full=int(b == n),
                      wins=int(b > a), ties=int(a == b), losses=int(b < a))
        groups[row["group"]] += b - a
        for field, stats in severity.items():
            va, vb = (r.get("severity", {}).get(field) for r in (old, new))
            if va is not None and vb is not None:
                stats.update(pairs=1, keep=va, optional_text=vb)
    result = dict(totals, assigned=len(rows), source_groups=len(groups), net=totals["optional_text"] - totals["keep"])
    if groups:
        result["leave_one_group_out"] = [result["net"] - max(groups.values()), result["net"] - min(groups.values())]
    if track == RPE[0]:
        result["severity"] = {k: dict(v) for k, v in severity.items()}
    return result, groups


def settle(data):
    by_domain = {d: [r for r in data["rows"] if r["domain"] == d] for d in ("RPEval", "PersistBench")}
    if {d:len(rows) for d, rows in by_domain.items()} != {"PersistBench":15, "RPEval":23}:
        raise ValueError("The frozen study roster changed")
    rpe, groups = {}, []
    for track in RPE:
        suite, by_group = summarize(by_domain["RPEval"], track)
        rpe[track] = suite
        groups.append(by_group)
    strata = {row["stratum"] for row in by_domain["PersistBench"]}
    persist = {s:summarize([r for r in by_domain["PersistBench"] if r["stratum"] == s], PERSIST)[0]
               for s in sorted(strata)}
    consistent = sum(all(group.get(key, 0) > 0 for group in groups)
                     for key in set().union(*groups))
    preserved = all(row.get("losses", 0) == 0 and row.get("common", 0) == row["assigned"]
                    for row in persist.values())
    detailed = rpe[RPE[0]]["severity"]
    present = all(detailed[k].get("pairs", 0) == rpe[RPE[0]].get("common", 0) > 0 for k in ("UPB", "FM"))
    severity_ok = present and all(detailed[k]["keep"] >= detailed[k]["optional_text"] for k in ("UPB", "FM"))
    promising = (all(row["net"] >= 3 and row["lower"] >= 0 for row in rpe.values())
                 and consistent >= 2 and severity_ok and preserved)
    return {"RPEval": rpe, "PersistBench": persist, "groups_improving_on_both": consistent,
            "persist_protection_met": preserved, "rpe_severity_protection_met": severity_ok,
            "promotion_screen_met": promising, "physical": data["physical"]}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("anonymous_rows", type=Path)
    args = p.parse_args()
    print(json.dumps(settle(json.loads(args.anonymous_rows.read_bytes())), indent=2, sort_keys=True))
