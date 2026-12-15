"""Validate the rescue set, distinct answer groups, local gains and full paired changes."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import intent_results as aux
import unified_grading_results as joined
from confirmation_results import require
from support_results import load
from advice_use_results import paired

LOCK = "3d307514c0693738af080b7595b4c334aa82d0e424aa85ed191a5482bfbed92a"
INPUTS = "398d4e293028f418586592ae2a219e3cc97d2a83e4156a19a7875f3b6ce3caf6"
GRADING = "952e9faeb6f465a8840f1ffcec220ee1bdca0a37ec2870fc57d63a69e8088008"
ARMS = ("deployed","optional","decisive","review")


def parents():
    rows,chg,_ = joined.recover()
    votes = load("priority")
    released = {r["label"]:chg.get(r["label"],{}).get("candidate",r["scores"]["v41"]) for r in rows}
    cases = {k for k,v in votes.items() if aux.policy.should_read(v["action"],v["order"],1) and k not in chg}
    other = aux.prepare(load("intent"),load("intent_meta"))
    prior = {r["label"]:r["scores"]["strict"] for r in other}
    missing = {r["label"] for r in other if not r["groups"]["strict"]
               and aux.policy.should_read(r["action"],r["order"],1)}
    require((len(released),len(cases),len(prior),len(missing))==(600,8,240,5),"Changed cohort")
    return dict(released=(released,cases),auxiliary=(prior,missing))


def verify(arms,group):
    require(set(arms)==set(group)==set(ARMS),"Missing variant")
    seen = {}
    for a in ARMS:
        s = arms[a]
        require(set(s)==set(aux.FIELDS) and s["Micro"]==s["Macro"] in (0,1)
                and all(type(v) is int and 0<=v<=5 for v in s.values()),"Invalid single score")
        i = group[a]
        require(type(i) is int and 0<=i<=len(seen) and seen.setdefault(i,s)==s,"Different repeated score")


def summarize(data,grading):
    require(data["version"]==LOCK and data["inputs"]==INPUTS and grading["version"]==GRADING,
            "Changed checks")
    cohorts = parents()
    keys = set.union(*(v[1] for v in cohorts.values()))
    rows,groups = data["rows"],grading["groups"]
    judges = grading["judges"]
    require(set(rows)==set(groups)==keys and set(judges)==set(joined.EXTRA)
            and all(set(d)==keys for d in judges.values()),"Missing cases")
    require(sum(len(set(g.values())) for g in groups.values())==46,"Wrong reuse count")
    controls = load("role_instruction")["rows"]
    result = {}
    for name,(base,cases) in cohorts.items():
        original = {}
        for k in sorted(cases):
            r = rows[k]
            require(r["decision"] in {"edit","keep","invalid"} and
                    (r["decision"]=="edit" or not r["changed"]) and
                    (groups[k]["review"]!=groups[k]["deployed"])==r["changed"],"Changed edit")
            require(set(r["scores"])==({"review"} if name=="auxiliary" else set(ARMS[1:])),"Wrong roster")
            original[k] = dict(deployed=base[k],**r["scores"])
            if name=="auxiliary":
                original[k].update(controls[k]["scores"])
        scores = {joined.SOURCE:original, **judges}
        detail = {}
        for model,arms in scores.items():
            detail[model] = {}
            for k in cases:
                verify(arms[k],groups[k])
            for a in ARMS[1:]:
                changes = paired((arms[k]["deployed"]["Macro"],arms[k][a]["Macro"]) for k in cases)
                shifts = {f:sum(arms[k][a][f]-arms[k]["deployed"][f] for k in cases)
                          for f in ("Judge","UPB","FB")}
                detail[model][a] = dict(changes,delta_sum=shifts)
        whole = {}
        for a in ARMS:
            totals = Counter()
            for k,s in base.items():
                totals.update(original[k][a] if k in cases else s)
            n = len(base)
            whole[a] = dict(correct=totals["Macro"],macro=round(totals["Macro"]*100/n,3),
                            micro=round(totals["Micro"]*100/(1906 if n==600 else n),3),
                            severity=round(totals["Judge"]/n,4),underuse=round(totals["UPB"]/n,4),
                            filter_bubble=round(totals["FB"]/n,4))
        result[name] = dict(decisions=dict(Counter(rows[k]["decision"] for k in sorted(cases))),
                            local=detail,full_qwen=whole)
    return result


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args=p.parse_args()
    data=summarize(load("advice_review"),load("advice_review_grading"))
    if args.save:
        args.save.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(data==json.loads(args.check.read_bytes()),"Changed findings")
    for scope,item in data.items():
        print(scope,item["decisions"])
        for model,v in item["local"].items():
            print(model, {a:(r["gains"],r["losses"]) for a,r in v.items()})
        print(item["full_qwen"]["optional"])
