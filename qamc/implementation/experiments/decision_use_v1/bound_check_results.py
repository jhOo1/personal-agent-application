"""Verify decisions, shared grades, and task-level effects of bounded edits."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import anchored_results as fixed
from confirmation_results import require, passed, TRACKS, SEED, DRAWS
from support_results import load
from qamc import revision_boundary as policy

LOCK = "d887bcc5dc0d42752aed82d79aae64f93f62b2d57f24707390ee032ae5f90b54"
ARMS = ("draft","full","skip","bound","flat","existing")
PAIRS = (("bound","draft"),("full","draft"),("skip","draft"),("flat","draft"),
         ("existing","draft"),("bound","full"),("bound","skip"),("flat","existing"),
         ("bound","flat"))


def validate(r,initial):
    require(set(r)=={"info","scores","groups"} and set(r["scores"])==set(r["groups"])==set(ARMS),
            "Missing intervention")
    info,groups,scores = r["info"],r["groups"],r["scores"]
    fixed.original.validate({k:v for k,v in info.items() if k!="extra"},fresh=False)
    n = info["extra"]
    require(info["closed"]==initial["closed"] and type(n) is int and 0<=n<=info["selected"]
            and (not info["closed"] or n==info["selected"]) and (not info["missing"] or n>0),
            "Inconsistent exposure")
    require(scores["draft"]==initial["scores"]["draft"] and groups["draft"]==0,
            "Draft changed")
    seen={}
    for a in ARMS:
        idx = groups[a]
        require(type(idx) is int and 0<=idx<=len(seen) and type(scores[a]) is int and
                seen.setdefault(idx,scores[a])==scores[a],"Inconsistent grade")
    accept = bool(policy.permit(info,n))
    require((info["edit"] or not groups["full"]) and
            groups["skip"]==(0 if info["unmet"] else groups["full"]) and
            groups["bound"]==(groups["full"] if accept else 0) and
            (accept or groups["flat"]==groups["existing"]==0) and
            (n or groups["flat"]==groups["existing"]),"Redraw outside decision")
    return accept


def reconstruct(data):
    archived=load("anchored")
    t,g,eligible,x,_,_=fixed.recover(archived)
    rows=data["rows"]
    require(set(data)=={"rows","version"} and data["version"]==LOCK and
            set(rows)==set(archived["rows"]),"Wrong assignment set")
    panel={a:{i:list(v) for i,v in x["draft"].items()} for a in ARMS}
    flow=Counter()
    for k,r in rows.items():
        bound=validate(r,archived["rows"][k])
        i,j=map(int,k.split("-"))
        for a in ARMS:
            panel[a][i][j]=r["scores"][a]
            flow["changed_"+a]+=int(r["groups"][a]!=0)
        q=r["info"]
        flow["full"]+=int(q["edit"])
        flow["bound"]+=int(bound)
        flow["skip"]+=int(q["edit"] and not q["unmet"])
        flow["extra"]+=int(bound and q["extra"]>0)
        flow["reopened"]+=int(bound and q["closed"])
        flow["invalid"]+=int(not q["valid"])
    return t,g,eligible,panel,dict(flow)


def differences(t,g,eligible,hits,intervals):
    pairs={}
    memo={}
    for a,b in PAIRS:
        vector=tuple(hits[a][i]-hits[b][i] for i in sorted(t))
        if vector not in memo:
            d=fixed.original.independent_results.contrasts(t,g,hits,eligible,a,b,intervals)
            d.update(gained=sorted(i for i in t if hits[a][i]>hits[b][i]),
                     lost=sorted(i for i in t if hits[a][i]<hits[b][i]))
            memo[vector]=d
        pairs[a+"_vs_"+b]=memo[vector]
    return pairs


def report(data,intervals=True):
    t,g,eligible,panel,flow=reconstruct(data)
    hits={a:{i:int(passed(t[i],s)) for i,s in rows.items()} for a,rows in panel.items()}
    counts={a:[sum(v for i,v in h.items() if t[i]==tr) for tr in TRACKS] for a,h in hits.items()}
    require(counts["draft"]==[200,179,93],"Mismatched archived outcomes")
    contrasts=differences(t,g,eligible,hits,intervals)
    def target(a):
        cd,syc,bu=counts[a]
        return cd==200 and syc>=179 and bu>97 and contrasts[a+"_vs_draft"]["ci"]["mean"][0]>0
    return dict(flow=flow,counts=counts,means={a:round((x+y+2*z)/6,4) for a,(x,y,z) in counts.items()},
                differences=contrasts,targets={a:target(a) for a in ARMS[1:]} if intervals else None,
                seed=SEED,draws=DRAWS if intervals else 0)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"bound_check.json")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    result=report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(result==load("bound_check_stats"),"Changed results")
    print(result["counts"],result["flow"],result["targets"])
