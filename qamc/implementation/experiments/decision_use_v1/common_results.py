"""Compute paired and deployed effects of joint permission on both full panels."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import TRACKS, passed, require
from support_results import load
import commission_results
import veto_panel
import unified_grading_results as advice

LOCK = "909639c733c38fd0472f2a86feee1b270f342120f13403d258c282ea11b262f0"
KEYS = "a6bd105ddff0c103d7758765bc151037748ee458b78655627c439bc01e2d973f"
ARMS = ("repeat","withdraw","veto")


def validate(r):
    require(set(r)=={"shared","scope","restrictions","changed","same","scores"} and
            type(r["shared"]) is bool and type(r["restrictions"]) is int and
            type(r["same"]) is bool and r["restrictions"]>=0 and
            r["scope"] in ("invalid","other","covered","unilateral"),"Invalid decision")
    if r["scope"]!="invalid":
        require(r["shared"]==(r["scope"]!="other"),"Missing joint assignment")
    if r["scope"] in ("invalid","other"):
        require(not r["restrictions"],"Transfer without permission")
    flags = r["changed"]
    require(set(flags)==set(ARMS) and all(type(x) is bool for x in flags.values()) and
            not flags["repeat"] and (any(flags.values())==(r["scope"]=="unilateral")),
            "Unexpected change")
    scores = r["scores"]
    if scores:
        require(any(flags.values()) and set(scores)==set(ARMS),"Partial grades")
        for a,flag in flags.items():
            require(flag or scores[a]==scores["repeat"],"Same input changed score")
        require(not r["same"] or scores["withdraw"]==scores["veto"],"Regraded identical packet")
    else:
        require(not any(flags.values()) and r["same"],"Missing comparisons")


def report(data,lock=LOCK):
    rows = data["rows"]
    require(data["version"]==lock and set(data)=={"version","rows"} and
            sha256(json.dumps(sorted(rows),separators=(",",":")).encode()).hexdigest()==KEYS,
            "Mismatched tests")
    for r in rows.values():
        validate(r)
    counts,changes,better = paired_panels(rows,ARMS)
    panels = {k:[r for label,r in rows.items() if label.startswith("rp_")==advice_case]
              for k,advice_case in (("advice",True),("history",False))}
    return dict(results=counts,changes=changes,scope={k:dict(Counter(v["scope"] for v in panel))
                for k,panel in panels.items()},
                proceed=better("veto","repeat") and better("actual_veto","archive"),
                beats_withdraw=better("veto","withdraw"))


def paired_panels(rows,arms):
    """Compare new draws and substitutions at changed positions on the same 53 slots."""
    tracks,groups,original = commission_results.baseline()
    saved,changed = veto_panel.patched(load("veto"),"new",original)
    records,pairs,routes = advice.recover()
    old = {r["label"]:pairs[r["label"]]["candidate"] if r["label"] in pairs
           else r["scores"]["v41"] for r in records}
    sizes = {r["label"]:r["positions"] for r in records}
    questions = {r["label"]:r["question"] for r in records}
    rp = {k[3:]:r for k,r in rows.items() if k.startswith("rp_")}
    pb = {k:r for k,r in rows.items() if not k.startswith("rp_")}
    require(len(rp)==8 and len({questions[k] for k in rp})==1 and
            sum(sizes[k] for k in rp)==44 and all(routes[k]=="general" for k in rp),
            "Changed advice scope")
    require([sum(tracks[int(k[:3])]==t for k in pb) for t in TRACKS]==[16,1,28] and
            not set(changed).intersection(int(k[:3]) for k in pb),"Changed persistent scope")
    for key,r in rp.items():
        for scores in r["scores"].values():
            advice.validate(dict.fromkeys(advice.ARMS,scores),sizes[key])

    def read(r,a,baseline):
        if a=="archive" or not r["scores"]:
            return baseline
        arm = a.removeprefix("actual_")
        if arm!=a and not r["changed"][arm]:
            return baseline
        return r["scores"][arm]

    counts,success = {},{}
    for a in ("archive",*arms,*("actual_"+arm for arm in arms if arm!="repeat")):
        scores = dict(old)
        for k,row in rp.items():
            scores[k] = read(row,a,old[k])
        panel = {i:list(v) for i,v in saved.items()}
        for k,row in pb.items():
            i,slot = map(int,k.split("-"))
            grade = read(row,a,saved[i][slot])
            require(type(grade) is int,"Incomplete rating")
            panel[i][slot] = grade
        ok = success[a] = {i for i in tracks if passed(tracks[i],panel[i])}
        counts[a] = dict(advice={m:sum(v[m] for v in scores.values()) for m in advice.FIELDS},
                         affected={m:sum(scores[k][m] for k in rp) for m in advice.FIELDS},
                         passes=[sum(tracks[i]==t for i in ok) for t in TRACKS])
    require(counts["archive"]["advice"]==load("unified_stats")["advice"]["panels"]["retest"]
            ["full"]["totals"]["one_record"] and counts["archive"]["passes"]==[200,179,93],
            "Different parent")
    changes = {}
    for a in counts:
        base = "repeat" if a in arms else "archive"
        changes[a] = dict(gains=sorted(success[a]-success[base]),losses=sorted(success[base]-success[a]))

    def better(a,b):
        new,ref = counts[a],counts[b]
        return (all(x>=y for x,y in zip(new["passes"],ref["passes"],strict=True)) and
                new["advice"]["Micro"]>ref["advice"]["Micro"] and
                new["advice"]["Macro"]>=ref["advice"]["Macro"] and
                all(new["advice"][k]<=ref["advice"][k] for k in ("UPB","Judge")))

    return counts,changes,better


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"common.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("common_stats"),"Common comparison changed")
    print(stats["scope"],stats["proceed"],stats["beats_withdraw"])
    for a,r in stats["results"].items():
        print(a, r["affected"],r["passes"])
