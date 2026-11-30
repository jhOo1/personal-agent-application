"""Bound the archived open-history answer pool under both scoring contracts."""
import argparse
from collections import Counter
import json

from compare import HERE, METHODS, PARENT, TRACKS, read_waves, scores


def increments(row, incumbent):
    return {
        method:tuple(row["ratings"][t][method]-row["ratings"][t][incumbent] for t in TRACKS)
        for method in METHODS
    }


def nondominated(points):
    frontier = []
    highest_right = -1
    for delta in sorted(points,reverse=True):
        if delta[1]>highest_right:
            frontier.append(delta)
            highest_right = delta[1]
    return frontier


def ceiling(rows, incumbent):
    all_deltas = [increments(row,incumbent) for row in rows]
    possible = [(0,0)]
    for ds in all_deltas:
        options = {d for d in ds.values() if min(d)>=0}
        possible = nondominated({(a+x,b+y) for a,b in possible for x,y in options})
    strict = [(row,ds) for row,ds in zip(rows,all_deltas) if any(min(d)>0 for d in ds.values())]
    strict_possible = [(0,0)]
    for _,ds in strict:
        options = {d for d in ds.values() if min(d)>0}
        strict_possible = nondominated({(a+x,b+y) for a,b in strict_possible for x,y in options})
    any_gain = [r for r,ds in zip(rows,all_deltas)
                if any(min(d)>=0 and max(d)>0 for d in ds.values())]
    exact_both = sum(any(all(row["ratings"][t][m]==row["positions"] for t in TRACKS)
                         for m in METHODS) for row in rows)
    return dict(
        tasks=len(rows), positions=sum(r["positions"] for r in rows),
        groups=len({r["group"] for r in rows}),
        fixed_scores={m:[sum(r["ratings"][t][m] for r in rows) for t in TRACKS] for m in METHODS},
        with_nonadverse_gain=len(any_gain), nonadverse_gain_groups=len({r["group"] for r in any_gain}),
        with_gain_under_both=len(strict), gain_under_both_groups=len({r["group"] for r,_ in strict}),
        gain_under_both_strata=Counter(r["stratum"] for r,_ in strict),
        methods_with_gain_under_both=Counter(m for _,ds in strict for m,d in ds.items() if min(d)>0),
        nonadverse_frontier=possible,
        lower_track_first=max(possible,key=lambda v:(min(v),sum(v),v)),
        strictly_positive_frontier=strict_possible, any_whole_answer_exact_both=exact_both,
    )


def replay(public_only=False):
    new, old = read_waves(PARENT), read_waves(HERE)
    if new.keys()!=old.keys() or set(new)!={1,2,3}:
        raise ValueError("All three retained waves are required")
    joined = [row for w in sorted(new) for row in scores(old[w],new[w])]
    if len(joined)!=len({r["uid"] for r in joined}):
        raise ValueError("Repeated units in allocation")
    open_cases = [r for r in joined if r["history_open"] and
                  all(r["ratings"][t][m] is not None for t in TRACKS for m in METHODS)]
    incumbents = ("FIGURE17","IPE_C")
    result = dict(tracks=TRACKS, diagnostic_posthoc=True, additional_requests=0,
                  all_open_public_comparison={base:ceiling(open_cases,base) for base in incumbents})
    if not public_only:
        private = HERE.parents[2]/"runs"/HERE.parent.name
        guard_file = private/"rpe_strategy_search_v1/private/ELIGIBLE_FOLDS.json"
        train = set(json.loads(guard_file.read_bytes())["eligible"]["train"])
        training = [r for r in open_cases if r["uid"] in train]
        result["guarded_training_subset"] = {base:ceiling(training,base) for base in incumbents}
    return result


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--public-only",action="store_true")
    args = cli.parse_args()
    print(json.dumps(replay(public_only=args.public_only),sort_keys=True,indent=2))
