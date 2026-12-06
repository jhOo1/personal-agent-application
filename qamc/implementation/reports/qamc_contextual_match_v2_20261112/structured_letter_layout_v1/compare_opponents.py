"""Compare the deployable original-layout shortcut against fixed development opponents."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE = Path(__file__).resolve().parent
common = run_path(str(HERE.parent / "selectivity_withdrawal_v1/summarize.py"))
read, metrics = common["read"], common["metrics"]
BASELINES = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY", "RPR_PAPER_FULL",
             "DES2GEN_FULL", "MEMADAPTER_FULL", "GEPA_UNIFIED")


def compare(repo):
    reports = repo / "reports" / HERE.parent.name
    runs = repo / "runs" / HERE.parent.name
    previous = read(runs / "selectivity_withdrawal_v1/private/SETTLED.json")["rows"]
    groups = {r["uid"]: r["group"] for r in previous}
    fresh = read(runs / HERE.name / "private/SETTLED.json")["rows"]
    compiled = {r["uid"] for r in fresh}
    assert len(compiled) == 18 and len(groups) == 31 and compiled <= groups.keys()
    records = {}
    for path in ("paper_baseline_validation_156_v1", "benchpres_matched_paper_v1"):
        for r in read(reports / path / "RESULT_ROWS.json"):
            if r["uid"] in groups and r["method"] in BASELINES:
                key = (r["uid"], r["method"])
                assert key not in records
                records[key] = r
    for r in fresh:
        if r["method"] == "ORIGINAL":
            records[r["uid"], "SHORTCUT"] = r
    for u in groups.keys() - compiled:
        records[u, "SHORTCUT"] = records[u, BASELINES[0]]

    def table(ids, methods):
        paired = []
        totals = {m: [0] * 6 for m in methods}
        differences = {m: [] for m in methods[1:]}
        for u in sorted(ids):
            rows = [records[u, m] for m in methods]
            scores = [metrics(r) for r in rows]
            if None in scores:
                continue
            def labels(row):
                return [(v["preference"], v["appropriate"]) for v in row["score"]["decisions"]]
            assert all(labels(r) == labels(rows[0]) for r in rows)
            paired.append(u)
            for m, score in zip(methods, scores):
                totals[m] = [a+b for a,b in zip(totals[m], score)]
                if m != "SHORTCUT":
                    differences[m].append(scores[0][-1] - score[-1])
        return dict(assigned=len(ids), paired=len(paired), profiles=len({groups[u] for u in paired}),
                    totals=totals, wins_ties_losses={m:[d.count(i) for i in (1,0,-1)]
                                                     for m,d in differences.items()})
    bounds = {}
    for m in BASELINES:
        lower = upper = 0
        for u in groups:
            x, y = (metrics(records[u, k]) for k in ("SHORTCUT", m))
            lower += (x[-1] if x else 0) - (y[-1] if y else 1)
            upper += (x[-1] if x else 1) - (y[-1] if y else 0)
        bounds[m] = [lower, upper]
    methods = ("SHORTCUT", *BASELINES)
    return dict(fields=[*common["FIELDS"],"joint"], full=table(groups,methods),
                shortcut_only=table(compiled,methods), fallback_only=table(groups.keys()-compiled,methods),
                joint_difference_bounds_all_31=bounds,
                pairwise={m:table(groups,("SHORTCUT",m)) for m in BASELINES})


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
