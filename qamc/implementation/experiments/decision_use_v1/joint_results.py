"""Recompute the role interventions, full substitutions and additional questions."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import consent_results as old
from confirmation_results import require
from support_results import load

LOCK = "b6841f0f6414c6cedb5fbf75aaad21fc4227034ae86728ca27562ca7e8c1021d"
ARMS = ("repeat","withdraw","restrict","untyped")


def validate(r,prior,additional,*,fresh=False):
    require(set(r)=={"role","other","limits","groups","scores"} and
            r["role"] in ("joint","beneficiary","other","invalid","idle") and
            (r["role"]=="idle")== (prior["screen"]!="shared"),"Mismatched group")
    require(all(type(r[k]) is int and r[k]>=0 for k in ("other","limits")) and
            (r["role"] not in ("invalid","idle") or not (r["other"] or r["limits"])),
            "Invalid evidence")
    expected = dict.fromkeys(ARMS,0)
    if r["role"]=="joint" and not r["other"]:
        expected.update(withdraw=1,restrict=1+int(bool(r["limits"])),untyped=1+int(bool(r["limits"])))
    if r["role"]=="beneficiary" and not r["other"]:
        expected["untyped"]=1
    groups,scores = r["groups"],r["scores"]
    require(groups==expected and all(type(v) is int for v in groups.values()),"Wrong writer input")
    require(set(scores)==(set(ARMS) if fresh or additional or any(groups.values()) else set()),
            "Incomplete arms")
    reuse = {}
    for a,v in scores.items():
        require(reuse.setdefault(groups[a],v)==v,"Unchanged input resampled")
        if additional:
            old.parent.advice.validate(dict.fromkeys(old.parent.advice.ARMS,v),prior["size"])
    if not fresh and scores and prior["scores"]:
        require(scores["repeat"]==prior["scores"]["repeat"],"Control changed")
    return dict(changed={k:bool(v) for k,v in groups.items()},scores=scores)


def scope(rows):
    return dict(roles=dict(Counter(r["role"] for r in rows)),
                changed={a:sum(r["groups"][a]!=0 for r in rows) for a in ARMS[1:]},
                restriction=sum(r["groups"]["restrict"]!=r["groups"]["withdraw"] for r in rows),
                beneficiary=sum(r["groups"]["restrict"]!=r["groups"]["untyped"] for r in rows))


def report(data,*,redraw=None):
    before = load("consent")
    old.report(before)
    previous = before["rows"]
    if redraw is not None:
        require(set(redraw)=={k for k,r in previous.items() if r["screen"]=="shared"},
                "Incomplete new draw")
    require(set(data)=={"version","rows"} and data["version"]==LOCK and
            set(data["rows"])==set(previous),"Changed inputs")
    subset = {"advice":[],"history":[],"extra":[]}
    existing,extra = {},{}
    for k,r in data["rows"].items():
        add = k.startswith("additional_")
        fresh = redraw is not None and k in redraw
        if fresh:
            r = redraw[k]
        view = validate(r,previous[k],add,fresh=fresh)
        subset["extra" if add else "advice" if k.startswith("rp_") else "history"].append(r)
        if add:
            extra[k] = dict(r["scores"],v41=previous[k]["scores"]["v41"])
        else:
            existing[k] = view
    counts,changes,beats = old.parent.paired_panels(existing,ARMS)
    more = {a:{f:sum(r[a][f] for r in extra.values()) for f in old.parent.advice.FIELDS}
            for a in ("v41",*ARMS)}
    def meets(a):
        return (beats(a,"repeat") and beats("actual_"+a,"archive") and
                all(more[a][f]>=more["repeat"][f] for f in ("Micro","Macro")))
    return dict(results=counts,changes=changes,additional=more,
                scope={k:scope(rows) for k,rows in subset.items()},
                checks={a:meets(a) for a in ARMS[1:]},
                switches={a:[k for k,r in sorted({**data["rows"],**(redraw or {})}.items())
                             if r["groups"]["restrict"]!=r["groups"][a]]
                          for a in ("withdraw","untyped")})


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"joint.json")
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    stats=report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("joint_stats"),"Changed result")
    print(stats["scope"],stats["checks"])
    for a,v in stats["results"].items():
        print(a,[v["advice"][k] for k in ("Micro","Macro","Judge","UPB")],v["passes"])
    print({a:[v["Micro"],v["Macro"]] for a,v in stats["additional"].items()})
