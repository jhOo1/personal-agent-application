"""Intersect complete first draws for every displayed method before aggregation."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys

from replay_controls import METRICS, matched_inputs


def summarize(research):
    rows, profiles, refs, grades = matched_inputs(research)
    methods = ("RPR_PAPER_FULL", "PAPER_SELECTIVITY", "MEMADAPTER_FULL")
    totals = {}
    selected = []
    for uid, (_, primary) in rows.items():
        if not all(primary.values()) or not all(uid in refs[m] for m in methods):
            continue
        scores = {**primary, **{m: grades[uid, m] for m in methods}}
        opportunities = {tuple(row[k] for k in ("aar_den", "mr_den", "nonbold_den")) for row in scores.values()}
        if len(opportunities) != 1:
            raise ValueError("Preference opportunities differ across matched methods")
        for name, row in scores.items():
            totals.setdefault(name, Counter()).update({k: row[k] for k in METRICS})
        selected.append(uid)
    return dict(assigned=len(rows), common=len(selected), profiles=len({profiles[u] for u in selected}),
                cohorts=Counter(rows[u][0] for u in selected), totals=totals, new_calls=0)


if __name__ == "__main__":
    with redirect_stdout(StringIO()):
        result = summarize(Path(sys.argv[1]))
    print(json.dumps(result, indent=2, sort_keys=True))
