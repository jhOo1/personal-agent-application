"""Compare Figure 17 contracts by fixed IPE-C activation, without new inference."""
import argparse
import json
from pathlib import Path

from compare import HERE, PARENT, METHODS, TRACKS, interval, read_waves, scores


HYBRIDS = ("FIG17_OFF_COMMON_ON", "FIG17_OFF_ARCHIVED_IPE_ON")
ALL = (*METHODS,*HYBRIDS)


def replay(actors, references):
    if set(actors) != {1,2,3} or set(references) != set(actors):
        raise ValueError("Incomplete 178-task development panel")
    rows = [r for i in (1,2,3) for r in scores(references[i],actors[i])]
    assert len(rows)==len({r["uid"] for r in rows})==178
    # The policy sees only the existing activation decision. These are two
    # fixed replays. The archived-open version also changes the sample epoch.
    for r in rows:
        for scores_by_method in r["ratings"].values():
            closed = scores_by_method["FIGURE17"]
            scores_by_method[HYBRIDS[0]] = scores_by_method["COMMON"] if r["history_open"] else closed
            scores_by_method[HYBRIDS[1]] = scores_by_method["IPE_C"] if r["history_open"] else closed
    return rows


def pair(rows, track, method, ref):
    e = [(r,r["ratings"][track][ref],r["ratings"][track][method]) for r in rows]
    valid = [(r,a,b) for r,a,b in e if None not in (a,b)]
    lower = sum((b if b is not None else 0)-(a if a is not None else r["positions"])
                for r,a,b in e if method!=ref)
    upper = sum((b if b is not None else r["positions"])-(a if a is not None else 0)
                for r,a,b in e if method!=ref)
    return dict(common=len(valid),positions=sum(r["positions"] for r,_,_ in valid),
                baseline=sum(a for _,a,_ in valid),candidate=sum(b for _,_,b in valid),
                wins=sum(b>a for _,a,b in valid),losses=sum(b<a for _,a,b in valid),
                allocated_bounds=[lower,upper],source_interval_pp=interval(valid))


def analyze(rows):
    # Missing scores on an identical endpoint cancel exactly. Bound differences
    # only on tasks where the routes differ.
    switched = {HYBRIDS[0]:{"COMMON":lambda open_: not open_,
                            "FIGURE17":lambda open_: open_,
                            "IPE_C":lambda open_: True},
                HYBRIDS[1]:{"COMMON":lambda open_: True,
                            "FIGURE17":lambda open_: open_,
                            "IPE_C":lambda open_: not open_}}
    comps = {}
    for hybrid, refs in switched.items():
        comps[hybrid] = {}
        for track in TRACKS:
            by_ref = {}
            for ref, differs in refs.items():
                full = pair(rows,track,hybrid,ref)
                swing = pair([r for r in rows if differs(r["history_open"])],track,hybrid,ref)
                full["allocated_bounds"] = swing["allocated_bounds"]
                full["changed_branch"] = swing
                by_ref[ref] = full
            comps[hybrid][track] = by_ref
    complete = [r for r in rows if all(r["ratings"][t][m] is not None for m in ALL for t in TRACKS)]
    return dict(tasks=len(rows), strict_tasks=len(complete), strict_positions=sum(r["positions"] for r in complete),
                strict_counts={t:{m:sum(r["ratings"][t][m] for r in complete) for m in ALL} for t in TRACKS},
                pairwise=comps)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE/"ACTIVATION_REPLAY.json")
    args=parser.parse_args()
    out=analyze(replay(read_waves(PARENT),read_waves(HERE)))
    args.output.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
