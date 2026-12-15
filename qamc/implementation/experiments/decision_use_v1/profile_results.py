"""Attribute the existing gains by presentation and number of successful letter draws."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from support_results import load
from confirmation_results import require
import unified_grading_results as grading
import letter_panel_results as letters


def advice():
    rows,main,routes = grading.recover()
    extra = load("unified_grading")
    require(extra["version"]==grading.LOCK and set(extra["judges"])==set(grading.EXTRA),
            "Different graders")
    judges = {grading.SOURCE:main,**extra["judges"]}
    require(all(v.keys()==routes.keys() for v in judges.values()),"Missing grades")
    grouped,detail = defaultdict(list),defaultdict(Counter)
    for r in rows:
        k = r["label"]
        form,size,_ = k.split("-")
        if k in routes:
            r = dict(r,scores=dict(v41=main[k]["v41"],one_record=main[k]["candidate"]))
            for name,pairs in judges.items():
                grading.validate(pairs[k],r["positions"])
                if size=="multi":
                    q = detail[str(r["question"])]
                    q[name] += pairs[k]["candidate"]["Micro"]-pairs[k]["v41"]["Micro"]
                    if name==grading.SOURCE:
                        q["n"]+=1
                        q["positions"]+=r["positions"]
        grouped[form+"_"+size].append(r)
    require(len(rows)==600 and len(grouped)==4 and all(len(g)==150 for g in grouped.values()),
            "Unexpected advice panel")
    expected = load("unified_stats")["advice"]["panels"]["retest"]["full"]
    overall = grading.prior.describe([r for g in grouped.values() for r in g])
    require(overall["totals"]==expected["totals"],"Different integrated grades")
    cells = {}
    for key,part in grouped.items():
        s = grading.prior.describe(part)
        ids = [r["label"] for r in part if r["label"] in routes]
        changes = {}
        for name,v in judges.items():
            tab = grading.count(v,ids)
            changes[name] = dict(wins=tab["wins"],losses=tab["losses"],exact=tab["net"],
                roles=tab["totals"]["candidate"]["Micro"]-tab["totals"]["v41"]["Micro"])
        cells[key] = dict(n=s["n"],positions=s["positions"],means=s["means"],
                          changed=len(ids),changes=changes)
    for name in judges:
        require(sum(v[name] for v in detail.values())==
                sum(v["changes"][name]["roles"] for k,v in cells.items() if k.endswith("_multi")),
                "Unmatched changes")
    return dict(cells=cells,multi_questions=detail)


def writing():
    data = load("letter_panel")
    letters.validate(data)
    freq = defaultdict(lambda:[0,0])
    for row in data["rows"]:
        for j,arm in enumerate(("original","final")):
            freq[row["task"],row["profile"]][j]+=row[arm][0]
    flow = Counter(tuple(v) for v in freq.values())
    r = load("letter_panel_stats")["panel"]
    require(len(freq)==390 and all(sum(n*pair[j] for pair,n in flow.items())==r[a]["passed"]
                                   for j,a in enumerate(("original","final"))),"Unmatched totals")
    profiles = {}
    for p in sorted({x["profile"] for x in data["rows"]}):
        subset = [x for x in data["rows"] if x["profile"]==p]
        require(len(subset)==117,"Missing profile")
        moved = [x for x in subset if x["final"][0]>x["original"][0]]
        totals = {a:dict(passes=sum(x[a][0] for x in subset),full=sum(x[a][1]==5 for x in subset),
                         applied=sum(x[a][2] for x in subset),applicable=sum(x[a][4] for x in subset))
                  for a in ("original","final")}
        profiles[str(p)] = dict(totals,improved=len(moved),
                                already_full=sum(x["original"][1]==5 for x in moved),
                                lost_full=sum(x["original"][1]==5>x["final"][1] for x in subset),
                                gained_full=sum(x["original"][1]<5==x["final"][1] for x in subset))
    return dict(profiles=profiles,changed_profiles=sorted({p for (t,p),(a,b) in freq.items() if a!=b}),
                passes_by_original_and_final=[[flow[i,j] for j in range(4)] for i in range(4)])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--write",action="store_true")
    path=HERE/"profile_stats.json"
    summary = dict(advice=advice(),letters=writing())
    if p.parse_args().write:
        path.write_text(json.dumps(summary,indent=1,sort_keys=True)+"\n",encoding="utf8",newline="\n")
    require(json.loads(path.read_bytes())==summary,"Profile report drift")
    print(summary["advice"]["multi_questions"],summary["letters"]["passes_by_original_and_final"])
