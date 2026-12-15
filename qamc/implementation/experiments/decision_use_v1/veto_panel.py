"""Reconstruct the changed-input panel and distinguish two different baselines."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/"src")]
from support_results import load
from confirmation_results import TRACKS, DRAWS, SEED, passed, require
import independent_results as comparisons
import unified_results
import veto_results as test


def patched(data, wave, previous):
    keys = load("commission")["rows"]
    switches, ratings = test.selected(data, wave, test.MAIN, keys)
    scores = {i:list(s) for i,s in previous.items()}
    changed = {}
    for k, enabled in switches.items():
        if enabled:
            i, slot = map(int,k.split("-"))
            changed[i] = "writing"
            scores[i][slot] = ratings[k]["assigned"]
    return scores, changed


def report(data):
    replicated = test.report(data)
    tracks, groups, panel, active = test.panels(load("commission"))
    original = panel["previous"]
    scores, changed = patched(data, "new", original)
    require(set(changed) <= set(active), "Unregistered writer change")
    current = replicated["waves"]["new"][test.MAIN]["actual"]
    hits = {a:{i:int(passed(tracks[i], s)) for i,s in series.items()}
            for a,series in (("previous",original),("veto",scores))}
    delta = comparisons.contrasts(tracks,groups,hits,changed,"veto","previous",True)
    require([sum(hits["veto"][i] for i,t in tracks.items() if t == track)
             for track in TRACKS] == current["passes"], "Deployment counts changed")
    controls = unified_results.persist(tracks, groups, scores)
    # The generic historical summary calls its experimental arm 'resolve'.
    for labels in (controls["percent"], *(x["hits"] for x in controls["by_track"].values())):
        labels["veto"] = labels.pop("resolve")
    shared = {}
    for judge in (test.MAIN, *test.OTHERS):
        a,b = [replicated["waves"][w][judge]["relative_to"]["repeat"] for w in ("old","new")]
        shared[judge] = {k:sorted(set(a[k]) & set(b[k])) for k in ("gains","losses")}
    old, _ = patched(data, "old", original)
    overlap = sum(passed(tracks[i], old[i]) == passed(tracks[i], scores[i]) for i in active)
    return dict(advance=replicated["advance"], repeated_paired_changes=shared,
                same_decisions_in_composed_panel=overlap, roster=len(active),
                controls=controls, incremental=delta, seed=SEED, draws=DRAWS)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    result = report(load("veto"))
    if args.save:
        args.save.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    else:
        require(json.loads(json.dumps(result)) == load("veto_panel"), "Panel drift")
    print(result["repeated_paired_changes"], result["incremental"])
    print(result["controls"]["percent"])
