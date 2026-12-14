"""Join disjoint public routes, preserve both general-reader draws and test sensitivity."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import require, DRAWS, SEED
from support_results import load
import priority_results as priority
import referent_recovery_results as recovery
import letter_panel_results as letters
import support_results as history


LOCK = "5a00a89a13511b2656de820c4535d0f006fb0f8829e094825640592c4bf325c2"


def validate(data, keys):
    require(data["version"] == LOCK and set(data["rows"]) == keys, "Changed general panel")
    parent = {r["label"]:r["scores"] for r in load("advice_retest")["rows"]}
    for key,r in data["rows"].items():
        arm, scores = r["origin"],r["scores"]
        require(arm in ("empty","support","new"), "Unknown writer input")
        if arm != "new":
            require(scores==parent[key][arm], "Reused input changed grade")
        require(set(scores)==set(parent[key]["v41"]) and
                all(type(v) is int and v>=0 for v in scores.values()) and
                scores["Macro"]<=1 and all(scores[k] <= 5 for k in scores if k!="Micro"),
                "Incomplete advice grade")


def aggregate(rows, general_only=False):
    scores = priority.complete.describe(rows)
    scores["paired"] = priority.complete.compare(rows)
    if general_only:
        return scores
    scores["split"] = {s:priority.complete.describe([r for r in rows if s in r["label"].split("-")])
                       for s in ("implicit","explicit","single","multi")}
    # Leave out the entire question including all its profiles and presentations.
    influence = {}
    for k in ("Macro","Micro"):
        effects = []
        for q in {r["question"] for r in rows}:
            selection = [r for r in rows if r["question"]!=q]
            denominator = sum(r["positions"] if k=="Micro" else 1 for r in selection)
            change = sum(r["scores"]["one_record"][k]-r["scores"]["v41"][k] for r in selection)
            effects.append(100*change/denominator)
        influence[k] = [round(f(effects),4) for f in (min,max)]
    scores["leave_one_question_out"] = influence
    return scores


def advice(data, first):
    original = priority.complete.reconstruct(load("profile_completion"))
    panel, reads = priority.project(original,load("priority"),"both")
    initial = {r["label"]:r for r in load("screen")["advice_cases"]}
    keys = {r["label"] for r in panel if r["wave"]=="advice_retest"}
    require(len(keys)==52 and keys==set(first)==set(initial) and not keys.intersection(reads),
            "Overlapping interventions")
    validate(data,keys)
    candidates = {"retest":{k:v["scores"] for k,v in data["rows"].items()}, "earlier":first}
    out = {}
    for wave,scores in candidates.items():
        full, general = [], []
        for r in panel:
            key = r["label"]
            if key in keys:
                base = (initial[key]["scores"]["v41"] if wave=="earlier" else r["scores"]["v41"])
                require(initial[key]["positions"]==r["positions"]>=scores[key]["Micro"],
                        "Changed position count")
                # one_record is the existing score summarizer's name for its second arm.
                r = dict(r,changed=True,scores=dict(v41=base,one_record=scores[key]))
                general.append(r)
            full.append(r)
        out[wave] = dict(full=aggregate(full), general=aggregate(general,True))
    diffs = [v["full"]["paired"] for v in out.values()]
    advance = all(d["Macro"]["ci"][0] > 0 and d["Micro"]["delta"] > 0 and
                  d["Judge"]["delta"] < 0 and d["UPB"]["delta"] < 0 for d in diffs)
    return dict(origins=dict(Counter(r["origin"] for r in data["rows"].values())),
                specialist_only=priority.complete.describe(panel), panels=out,
                advance=advance, stable_micro=all(d["Micro"]["ci"][0]>0 for d in diffs))


def persist(tracks, groups, scores):
    controls = history.extension()
    for src in load("support_comparison")["data"]["rows"]:
        controls[src["i"]] = dict(track=src["track"],draws=src["controls"])
    require(set(scores)==set(controls)==set(range(500)) and len(set(groups))==407 and
            all(c["track"]==tracks[i] for i,c in controls.items()),"Changed reference grades")
    rows = [dict(i=i,group=groups[i],ratings=scores[i]) for i in range(500)]
    r = history.summary(rows,controls,bootstrap=history.joint_bootstrap)
    r.pop("advance")
    r["percent"]["resolve"] = r["percent"].pop("checked")
    for counts in r["by_track"].values():
        counts["hits"]["resolve"] = counts["hits"].pop("checked")
    return r


def report(data):
    verified = load("unified_audit")
    require(verified["advice"]["shared_questions"]==0 and verified["history"]["verified_presentations"]==1246
            and verified["letters"]["presentations"]==1170, "Changed deployment")
    source = recovery.rebuild(load("referent_recovery"))
    tracks, groups, scores, earlier, *_ = recovery.strict.reconstruct(source)
    results = advice(data,earlier["resolve"])
    stat = letters.paired(letters.validate(load("letter_panel")))
    require(stat==load("letter_panel_stats")["panel"], "Letter drift")
    return dict(advice=results, letters=stat, persist=persist(tracks,groups,scores["resolve"]),
                draws=DRAWS, seed=SEED)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(result==json.loads(args.check.read_bytes()),"Different deployment metrics")
    for name,panel in result["advice"]["panels"].items():
        print(name,panel["full"]["paired"],panel["full"]["leave_one_question_out"])
    print(result["persist"]["percent"],result["letters"]["pp"])
