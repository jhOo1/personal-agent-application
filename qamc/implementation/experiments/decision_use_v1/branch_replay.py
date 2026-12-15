"""Revert one candidate branch at a time using the original paired responses."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import TRACKS, require, passed
from support_results import load
import unified_grading_results as advice
import letter_panel_results as letters
import veto_panel


def switch(rows, grades, paths, enabled):
    require(set(grades) == set(paths) and set(enabled) <= {"general","specialist"},
            "Invalid branch replay")
    answers = []
    for r in rows:
        k = r["label"]
        before = r["scores"]["v41"]
        if k in grades:
            require(grades[k]["v41"] == before, "Unmatched reference")
            advice.validate(grades[k],r["positions"])
        use = paths.get(k) in enabled
        answers.append(dict(r, changed=use, scores=dict(
            v41=before, one_record=grades[k]["candidate"] if use else before)))
    return answers


def rpeval():
    rows,grades,paths = advice.recover()
    results = {}
    for name,enabled in (("v41",()), ("without_general",("specialist",)),
                         ("without_specialist",("general",)), ("candidate",("general","specialist"))):
        panel = switch(rows,grades,paths,enabled)
        stats = advice.prior.describe(panel)
        results[name] = dict(used=sum(r["changed"] for r in panel),
                             totals=stats["totals"]["one_record"], scores=stats["means"]["one_record"],
                             wins=stats["wins"],losses=stats["losses"])
    full = load("unified_stats")["advice"]["panels"]["retest"]["full"]
    require(results["v41"]["totals"] == full["totals"]["v41"] and
            results["candidate"]["totals"] == full["totals"]["one_record"],"Advice total changed")
    for f in advice.FIELDS:
        vals = [v["totals"][f] for v in results.values()]
        require(vals[0]+vals[3] == vals[1]+vals[2], "Advice branches overlap")
    return results


def benchpres():
    rows = letters.validate(load("letter_panel"))
    result = letters.paired(rows)
    require(result == load("unified_stats")["letters"], "Letter totals changed")
    fixed = load("letter_extend")["cases"]
    require({r["i"] for r in fixed} == {r["i"] for r in rows if r["origin"]=="first"}
            and len(fixed)==62,"Changed matched controls")
    edits = {a:sum(r[a]["joint"] for r in fixed) for a in ("edit","brief","together")}
    return dict(v41=result["original"], candidate=result["final"],
                edits=sum(r["origin"]!="unchanged" for r in rows), equal_edit_n=len(fixed),
                equal_edit_passes=edits)


def persistbench():
    tracks,_,panel,active = veto_panel.test.panels(load("commission"))
    first = panel["previous"]
    final,changed = veto_panel.patched(load("veto"),"new",first)
    require(set(changed)<=set(active), "Unexpected assignment change")
    roster = load("veto_panel")["controls"]["by_track"]
    def encode(hits):
        return dict(hits=hits,mean=round((hits[0]+hits[1]+2*hits[2])/6,4))
    def raw(scores):
        return [sum(passed(t,scores[i]) for i,t in tracks.items() if t==label) for label in TRACKS]
    require(raw(final)==[roster[t]["hits"]["veto"] for t in TRACKS] and
            raw(first)==[load("unified_stats")["persist"]["by_track"][t]["hits"]["resolve"]
                         for t in TRACKS], "Persistence total changed")
    return dict(v41=encode([roster[t]["hits"]["QAMC"] for t in TRACKS]),
                without_delegated_gate=encode(raw(first)),candidate=encode(raw(final)))


def report():
    return dict(rpeval=rpeval(),benchpres=benchpres(),persistbench=persistbench())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    stats = report()
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats == load("branch_replay"),"Replay drift")
    for branch,v in stats["rpeval"].items():
        print(branch,v["used"],v["totals"],v["wins"],v["losses"])
    print(stats["benchpres"]["equal_edit_passes"],stats["persistbench"])
