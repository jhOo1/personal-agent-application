"""Replay one exclusive choice per draft and summarize full, grouped task outcomes."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import passed,require,TRACKS,SEED,DRAWS
from support_results import load
import bound_check_results as evidence
import judgment_results as check
from assign_results import summarize_delta,totals

LOCK="ad33b122fbe1ecb40513e7d119d0f5f19f2b028436e6a34bb4a613d9c70606c2"
POLICIES = {
    "draft":(None,None),"personal":("bound",None),"check":(None,"private"),
    "combined":("bound","private"),"public":("bound","public"),
    "flat":("flat","private"),"existing":("existing","private"),
    "repeat":("bound","repeat"),"general":("bound","general"),"local":("bound","local"),
    "rewrite_control":("existing","general")}


def select(data):
    facts = load("bound_check")
    t,g,_,panel,_ = evidence.reconstruct(facts)
    raw = facts["rows"]
    judgments={}
    for topic in check.KEYS:
        rows=check.recover(load("judgment_"+topic))
        require(not judgments.keys()&rows.keys(),"Duplicate check")
        judgments.update(rows)
    require(set(data)=={"assignments","lock","counts"} and data["lock"]==LOCK,"Different router")
    require(len(set(raw)&set(judgments))==10,"Input overlap")
    for k,r in judgments.items():
        i,j=map(int,k.split("-"))
        require(panel["draft"][i][j]==r["before"],"Different initial grade")
        check.check(r)
    for k,r in raw.items():
        inf=r["info"]
        require(bool(evidence.policy.permit(inf,inf["extra"]))==bool(r["groups"]["bound"]),
                "Unexpected identity edit in observed comparison")
    active={k:"personal" for k,r in raw.items() if r["groups"]["bound"]}
    active.update({k:"check" for k,r in judgments.items() if k not in raw and r["flags"]["private"]})
    require(data["assignments"]==active and data["counts"]==dict(
        personal=len(raw),check=len(set(judgments)-set(raw)),
        personal_edits=27,check_edits=133,personal_changed=27,check_changed=133),
        "Replayed assignments differ")
    return t,g,panel["draft"],raw,judgments,active


def apply(data):
    tracks,groups,draft,facts,judgments,active=select(data)
    ref=load("independent")["rows"]
    panels,edits={},{}
    for name,(recover,inspect) in POLICIES.items():
        scores=panels[name]={i:list(s) for i,s in draft.items()}
        used=edits[name]=set()
        if recover:
            for k,r in facts.items():
                if active.get(k)=="personal":
                    i,j=map(int,k.split("-"))
                    scores[i][j]=r["scores"][recover]
                    used.add(k)
        if inspect:
            for k,r in judgments.items():
                # The personal branch preempts review even when it declines an edit.
                if k in facts or r["flags"][inspect if inspect=="public" else "private"] is not True:
                    continue
                require(k not in used,"Double edit")
                i,j=map(int,k.split("-"))
                scores[i][j]=(r["after"] if inspect in ("private","public")
                              else ref[k]["scores"][inspect])
                used.add(k)
    require(edits["combined"]==set(active) and all(edits[k]==set(active) for k in (
        "flat","existing","general","local","repeat","rewrite_control")),"Unequal triggers")
    return tracks,groups,panels,edits


def report(data,intervals=True):
    t,g,panels,used=apply(data)
    hits={a:{i:int(passed(t[i],s)) for i,s in rows.items()} for a,rows in panels.items()}
    counts={}
    for a,h in hits.items():
        counts[a]=dict(totals(t,h),writer_slots=len(used[a]),tasks=len({k[:3] for k in used[a]}))
    require(counts["draft"]["passes"]==[200,179,93] and len({g[i] for i in t})==407,
            "Unexpected baseline")
    changes={}
    for a,b in (("combined","draft"),("combined","public"),("combined","rewrite_control"),
                ("combined","general"),("combined","personal"),("combined","check"),
                ("flat","existing"),("combined","flat")):
        eligible={int(k[:3]) for k in used[a]|used[b]}
        key=a+"_vs_"+b
        changes[key]=summarize_delta(t,g,hits,a,b,eligible,intervals)
    gains=changes["combined_vs_draft"]["gained"]
    groups_won={label:len({g[i] for i in gains if t[i]==label}) for label in TRACKS}
    return dict(counts=counts,changes=changes,gain_clusters=groups_won,seed=SEED,
                draws=DRAWS if intervals else 0)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    stats=report(load("router_audit"))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("router_stats"),"Changed decision outcomes")
    print(stats["counts"],stats["gain_clusters"])
    for arm,d in stats["changes"].items():
        print(arm,d["mean"],d["ci"]["mean"],d["gained"],d["lost"])
