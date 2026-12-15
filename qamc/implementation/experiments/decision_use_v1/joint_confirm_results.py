"""Recompute the repeat study and the complete scores for affected inputs only."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import joint_results as joint
from support_results import load
from confirmation_results import require

LOCK = "738acce13d5c3a752eb31793d55f3c977fb856d473433c5543dbe53f1a8229d7"


def advice(rows,reference):
    source = joint.old.parent.advice
    roster,comparisons,_ = source.recover()
    result = []
    for r in roster:
        k=r["label"]
        pair=comparisons.get(k)
        original=pair["candidate"] if pair else r["scores"]["v41"]
        row=rows.get("rp_"+k)
        changed=bool(row and row["groups"]["restrict"]!=0)
        edited=row["scores"]["restrict"] if changed else original
        result.append(dict(r,changed=changed,scores=dict(v41=original,one_record=edited)))
    def describe(part):
        out=source.prior.describe(part)
        return dict(n=out["n"],positions=out["positions"],changed=out["switched"],
                    wins=out["wins"],losses=out["losses"],original=out["means"]["v41"],
                    updated=out["means"]["one_record"])
    t=source.prior.describe(result)["totals"]
    require(t["v41"]==reference["archive"]["advice"] and
            t["one_record"]==reference["actual_restrict"]["advice"],"Unmatched substitutions")
    return dict(full=describe(result),**{s:describe([r for r in result if s in r["label"].split("-")])
                                      for s in ("explicit","implicit","single","multi")})


def report(data):
    require(data["version"]==LOCK and set(data)=={"version","rows"},"Stale study")
    first=load("joint")
    old=joint.report(first)
    require(old==load("joint_stats"),"Earlier study changed")
    fresh=joint.report(first,redraw=data["rows"])
    changes={}
    for k,r in data["rows"].items():
        x=first["rows"][k]
        if k.startswith("rp_"):
            changes[k]=[x["groups"]["restrict"]!=0,r["groups"]["restrict"]!=0]
    require(len(changes)==8,"New membership")
    return dict(repeat=fresh,first_advice=advice(first["rows"],old["results"]),
                new_advice=advice(data["rows"],fresh["results"]),intervened=changes,
                passed_twice=old["checks"]["restrict"] and fresh["checks"]["restrict"])


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"joint_confirm.json")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    stats=report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("joint_confirm_stats"),"Changed result")
    x=stats["repeat"]
    print(stats["passed_twice"],x["scope"],x["checks"])
    for a,v in x["results"].items():
        print(a,[v["advice"][k] for k in ("Micro","Macro","Judge","UPB")],v["passes"])
    print({a:[v["Micro"],v["Macro"]] for a,v in x["additional"].items()})
