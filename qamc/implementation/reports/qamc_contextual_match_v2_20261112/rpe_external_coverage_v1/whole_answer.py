"""Replay exact-task success on the strict six-method two-grader intersection."""
import argparse
import json
from pathlib import Path

from compare import HERE, METHODS, PARENT, TRACKS, read_waves, scores, strict


CANDIDATE = "FIGURE17"


def exact(row, method, track):
    return row["ratings"][track][method] == row["positions"]


def measure(cases):
    report = dict(tasks=len(cases), positions=sum(r["positions"] for r in cases),
                  groups=len({r["group"] for r in cases}))
    report["exact"] = {
        method: {**{t:sum(exact(r,method,t) for r in cases) for t in TRACKS},
                 "both":sum(all(exact(r,method,t) for t in TRACKS) for r in cases)}
        for method in METHODS
    }
    transitions = {}
    for method in METHODS:
        if method == CANDIDATE:
            continue
        transitions[method] = {}
        for track in TRACKS:
            wins = losses = exact_delta = imperfect_delta = 0
            for row in cases:
                candidate, control = (exact(row,m,track) for m in (CANDIDATE,method))
                delta = row["ratings"][track][CANDIDATE] - row["ratings"][track][method]
                wins += candidate and not control
                losses += control and not candidate
                if candidate or control:
                    exact_delta += delta
                else:
                    imperfect_delta += delta
            transitions[method][track] = dict(whole_wins=wins, whole_losses=losses,
                                               exact_transition_delta=exact_delta,
                                               both_imperfect_delta=imperfect_delta)
    return dict(report, comparisons=transitions)


def replay(actor, reference):
    if actor.keys() != reference.keys() or set(actor) != {1,2,3}:
        raise ValueError("All three registered generation and reference waves are required")
    cases = [r for wave in sorted(actor) for r in scores(reference[wave],actor[wave])]
    if len({r["uid"] for r in cases}) != len(cases):
        raise ValueError("Repeated task across waves")
    common = [r for r in cases if all(r["ratings"][t][m] is not None for m in METHODS for t in TRACKS)]
    published = strict(cases,TRACKS)
    if published["tasks"] != len(common):
        raise ValueError("Standard six-method intersection changed")
    panels = {"all":common,
              "history_open":[r for r in common if r["history_open"]],
              "history_closed":[r for r in common if not r["history_open"]],
              **{f"task_{label}":[r for r in common if r["stratum"] == label] for label in "ABC"}}
    report = dict(allocated=len(cases), strict=published, exact_panels={k:measure(v) for k,v in panels.items()})
    for t in TRACKS:
        for method, comparison in report["exact_panels"]["all"]["comparisons"].items():
            delta = published["counts"][t][CANDIDATE] - published["counts"][t][method]
            assert comparison[t]["exact_transition_delta"] + comparison[t]["both_imperfect_delta"] == delta
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE/"WHOLE_ANSWER.json")
    args = parser.parse_args()
    result = replay(read_waves(PARENT),read_waves(HERE))
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
