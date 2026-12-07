"""Profile-held-out replay on previously matched, exposed letters."""
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from replay import development_rows, measure
from unsupported_number_choice import read_ballots


def totals(cases, interval):
    counts = Counter()
    for group, ratio, candidates in cases:
        switch = interval[0] <= ratio < interval[1]
        counts.update(candidates[int(switch)])
        counts["switches"] += switch
    return counts


def calibrate(training):
    keep = (0, 0)
    base = totals(training, keep)
    eligible = []
    for band in [keep, *combinations((0, .25, .5, .75, 1), 2)]:
        v = totals(training, band)
        if v["joint"] >= base["joint"] and v["complete"] >= base["complete"] and v["mr"] <= base["mr"]:
            eligible.append((-v["combined"], v["switches"], band))
    return min(eligible)[2]


def run(repo):
    private = repo / "runs" / Path(__file__).parent.parent.name / "hybrid_des2gen_blind_v1/private/review"
    ballots = read_ballots(private)
    cases = []
    for _, info, card, rows in development_rows(repo):
        if not all(row and row.get("score") for row in rows.values()):
            continue
        a, b = (rows[k]["answer"] for k in ("hybrid", "formatted"))
        _, flags = ballots.pop((card["task"]["query"], a, b))
        candidates = []
        for k in ("hybrid", "formatted"):
            m = measure(rows[k]["score"])
            candidates.append(dict(m, flagged=int(flags[k]), combined=int(m["joint"] and not flags[k])))
        cases.append((info["group"], len(b)/len(a), candidates))
    assert len(cases) == 29 and not ballots
    heldout = Counter()
    folds = Counter()
    for g in sorted({r[0] for r in cases}):
        interval = calibrate([r for r in cases if r[0] != g])
        heldout.update(totals([r for r in cases if r[0] == g], interval))
        folds[str(interval)] += 1
    transitions = Counter()
    for case in cases:
        h = totals([case], (0, 0))
        s = totals([case], (0, 1))
        transitions[str((s["joint"]-h["joint"], s["flagged"]-h["flagged"], s["combined"]-h["combined"]))] += 1
    return dict(heldout=heldout, incumbent=totals(cases,(0,0)), shorter=totals(cases,(0,1)),
                fitted_intervals=folds, shorter_minus_incumbent_joint_flagged_combined=transitions)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
