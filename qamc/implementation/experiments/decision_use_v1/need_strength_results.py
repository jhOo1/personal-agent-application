"""Matched editing instructions with the same original draft, passage and source."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from random import Random
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from need_results import reconstruct, load, require, FIELDS, SEED, DRAWS, quantiles


def tally(rows,arm,compare="base"):
    changes=[r[arm]["Macro"]-r[compare]["Macro"] for r in rows]
    return dict(n=len(rows),gain=changes.count(1),loss=changes.count(-1),net=sum(changes),
                correct=sum(r[arm]["Macro"] for r in rows),
                total={f:sum(r[arm][f] for r in rows) for f in FIELDS[2:]})


def summarize(rows,ledger):
    by=defaultdict(list)
    groups=defaultdict(list)
    for r in rows:
        groups[r["group"]]
        key=r["key"]
        if key not in ledger:
            require(not r["grade"],"Missing positive review")
            continue
        require(r["grade"] in (1,2) and set(ledger[key])=={"light","repair"},"Incorrect comparison")
        for a,score in ledger[key].items():
            r[a]=r["base"] if score is None else score
            require(set(r[a])==set(FIELDS) and r[a]["Macro"]==r[a]["Micro"] in (0,1),"Incomplete grade")
        by[r["order"]+"-"+str(r["grade"])].append(r)
        if r["order"]=="BCA":
            groups[r["group"]].append(r["repair"]["Macro"]-r["light"]["Macro"])
    cells={k:{a:tally(v,a) for a in ("base","rescue","light","repair")} |
           {"repair_vs_light":tally(v,"repair","light")} for k,v in sorted(by.items())}
    rng=Random(SEED)
    totals=[(sum(v),len(v)) for _,v in sorted(groups.items())]
    diffs=[]
    for _ in range(DRAWS):
        sample=rng.choices(totals,k=len(totals))
        n=sum(t for _,t in sample)
        if n:
            diffs.append(100*sum(d for d,_ in sample)/n)
    out={}
    for policy in ("light","repair","graded","unresolved","scoped","within_scope"):
        for r in rows:
            arm="base"
            if r["order"]=="BCA" and r["grade"]:
                arm=policy
                if policy in ("graded","unresolved"):
                    arm="repair" if r["grade"]==2 else "light"
                if policy=="unresolved" and r["linked"]:
                    arm="existing"
                if policy in ("scoped","within_scope"):
                    arm="rescue"
            elif r["order"]=="BAC" and r["grade"]==2 and policy!="within_scope":
                arm=policy if policy in ("light","repair") else "repair"
            if policy=="unresolved" and r["order"]=="BCA" and r["linked"]:
                arm="existing"
            r["chosen"]=r[arm]
        out[policy]=tally(rows,"chosen")
    return dict(cells=cells,policies=out,bca_positive_repair_light_ci=quantiles(diffs))


def report():
    extra=load("need_strength")
    require(extra["inputs"]=="160e3c340701e91b40d98b750dc619dc9227a7de20bf8831474fe83c19dd8b92",
            "Changed editor inputs")
    panels=reconstruct()
    require(set(extra["rows"])=={r["key"] for p in panels.values() for r in p if r["grade"]},
            "Unpaired edits")
    return {name:summarize(rows,extra["rows"]) for name,rows in panels.items()}


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--check",type=Path)
    parser.add_argument("--save",type=Path)
    args=parser.parse_args()
    stats=report()
    for name,table in stats.items():
        print(name,table["bca_positive_repair_light_ci"])
        for k,v in table["policies"].items():
            print(k,v["correct"],v["gain"],v["loss"],v["total"])
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes())==stats,"Changed readout")
