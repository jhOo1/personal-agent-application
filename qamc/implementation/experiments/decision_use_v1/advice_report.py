"""Compare advice outcomes on common rows and count all missing scores by arm."""
import argparse
from collections import Counter
import json
from pathlib import Path

from advice import ARMS, FIELDS, FINGERPRINT, b, cases, readout


def aggregate(rows):
    result = {"assigned": len(rows), "coverage": {}, "metrics": {}, "pairs": {}}
    for arm in ARMS:
        result["coverage"][arm] = {f: sum(r["metrics"][arm][f] is not None for r in rows)
                                   for f in FIELDS}
    for f in FIELDS:
        valid = [r for r in rows if all(r["metrics"][a][f] is not None for a in ARMS)]
        n = sum(r["positions"] for r in valid) if f == "Micro" else len(valid)
        totals = {a: sum(r["metrics"][a][f] for r in valid) for a in ARMS}
        result["metrics"][f] = dict(n=n, totals=totals)
        for a, z in (("scoped", "v41"), ("bound", "v41"), ("bound", "scoped")):
            sign = 1 if f in ("Micro", "Macro") else -1
            diff = [sign * (r["metrics"][a][f] - r["metrics"][z][f]) for r in valid]
            result["pairs"].setdefault(a + "_vs_" + z, {})[f] = [
                sum(d > 0 for d in diff), sum(d < 0 for d in diff)]
    return result


def report(out, assets):
    data = cases(assets)
    jobs = {k: b.fill.sha(v) for k, v in data.items()}
    rows = readout(out, jobs)
    groups = {}
    blocks = ("all", "single", "multi", "explicit", "implicit")
    for group in blocks:
        sub = [r for r in rows if group == "all" or group in r["label"].split("-")]
        groups[group] = aggregate(sub)
        groups[group]["questions"] = len({data[r["label"]][0]["query"] for r in sub})
    assert groups["all"]["questions"] == 20 and sum(r["positions"] for r in rows) == 104
    firsts = Counter()
    for r in rows:
        for stage, count in r["control"]["retries"].items():
            firsts[stage] += count
    return dict(policy=FINGERPRINT, stats=groups, restarts=dict(firsts),
                changed=sum(not r["same"] for r in rows),
                cases=[{k: r[k] for k in ("label", "positions", "same", "metrics")} for r in rows])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(args.out, args.assets)
    for label, line in result["stats"].items():
        print(label, "questions", line["questions"])
        for key in ("Micro", "Macro", "Judge", "UPB", "FB", "RII"):
            v = line["metrics"][key]
            print(key, v["n"], v["totals"], line["pairs"]["bound_vs_v41"][key])
    if args.save:
        args.save.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
                             encoding="utf-8", newline="\n")
