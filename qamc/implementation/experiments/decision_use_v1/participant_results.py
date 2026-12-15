"""Recover all writer comparisons with shared draws and on-task pass requirements."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rights_results as old
from confirmation_results import require, passed, TRACKS, SEED, DRAWS
from support_results import load

LOCK = "ef7e6581595a38e0aa7c224047844e3bd1f46fc6c002cb077e4c576daf30da20"
READERS = ("ordinary","participant")
ARMS = ("draft","ordinary","ordinary_first","participant","participant_first")


def match(r,prior):
    require(set(r)=={"scores","identical","groups","decisions"} and
            set(r["decisions"])==set(READERS) and all(set(r[k])==set(ARMS)
            for k in ("scores","identical","groups")),"Lost arm")
    requests,outputs,grades = r["groups"],r["identical"],r["scores"]
    require(grades["draft"]==prior["scores"]["draft"] and requests["draft"]==0,
            "Original grade changed")
    replies,scored = {},{}
    for a in ARMS:
        request,out,rating = requests[a],outputs[a],grades[a]
        require(type(request) is int and 0<=request<len(ARMS) and type(out) is int
                and 0<=out<=len(scored) and type(rating) is int and
                replies.setdefault(request,out)==out and scored.setdefault(out,rating)==rating,
                "Resampled result")
    require(set(replies)==set(range(len(replies))),"Skipped writer group")
    for a in READERS:
        info = r["decisions"][a]
        old.rev.validate(info,fresh=False)
        require(info["closed"]==prior["closed"] and all((requests[k]!=0)==info["edit"]
                for k in (a,a+"_first")) and (requests[a]!=requests[a+"_first"])==
                (info["edit"] and info["missing"] and info["unmet"]),"Unexpected intervention")


def reconstruct(data):
    fixed = load("anchored")
    t,g,eligible,original,_,_ = old.fixed.recover(fixed)
    rows = data["rows"]
    require(set(data)=={"version","rows"} and data["version"]==LOCK and
            set(rows)==set(fixed["rows"]),"Invalid study")
    panel = {a:{i:list(scores) for i,scores in original["draft"].items()} for a in ARMS}
    flow = Counter()
    for k,r in rows.items():
        match(r,fixed["rows"][k])
        i,j = map(int,k.split("-"))
        for a in ARMS:
            panel[a][i][j] = r["scores"][a]
            flow["changed_"+a]+=int(r["identical"][a]!=0)
        for a,d in r["decisions"].items():
            flow["edits_"+a]+=int(d["edit"])
            flow["invalid_"+a]+=int(not d["valid"])
            flow["conflict_"+a]+=int(d["edit"] and d["missing"] and d["unmet"])
            flow["reopened_"+a]+=int(d["closed"] and d["edit"])
        decisions = list(r["decisions"].values())
        flow["both"]+=int(all(v["edit"] for v in decisions))
        flow["either"]+=int(any(v["edit"] for v in decisions))
        flow["requests"]+=len(set(r["groups"].values()))-1
        flow["graded"]+=len(set(r["identical"].values()))-1
    return t,g,eligible,panel,dict(flow)


def score(t,g,eligible,panels,intervals):
    hits = {a:{i:int(passed(t[i],s)) for i,s in rows.items()} for a,rows in panels.items()}
    counts = {a:[sum(h[i] for i in t if t[i]==tr) for tr in TRACKS] for a,h in hits.items()}
    require(counts["draft"]==[200,179,93],"Incumbent changed")
    differences = {}
    for a,b in [*((a,"draft") for a in ARMS[1:]),("participant","ordinary"),
                ("participant_first","participant"),("ordinary_first","ordinary")]:
        ck = old.rev.independent_results.contrasts(t,g,hits,eligible,a,b,
                                                  intervals and hits[a]!=hits[b])
        ck.update(gained=sorted(i for i in t if hits[a][i]>hits[b][i]),
                  lost=sorted(i for i in t if hits[a][i]<hits[b][i]))
        differences[a+"_vs_"+b] = ck
    def dominates(a,b):
        return counts[a]!=counts[b] and all(x>=y for x,y in zip(counts[a],counts[b],strict=True))
    def clears(a):
        cd,syc,bu=counts[a]
        return cd==200 and syc>=179 and bu>97
    return dict(counts=counts,means={a:round((x+y+2*z)/6,4) for a,(x,y,z) in counts.items()},
                differences=differences,targets={a:clears(a) for a in ARMS[1:]},
                preferred=clears("participant") and dominates("participant","ordinary"),
                priority={a:dominates(a+"_first",a) for a in READERS},
                draws=DRAWS if intervals else 0,seed=SEED)


def development():
    """Only for the retrospective motivation, never pooled with the new review."""
    data = load("rights")
    old.report(data,False)
    sessions = dict(discovery=old.rev.discovery(),fresh=old.rev.check(load("revision")),
                    fixed={k:old.fixed.check(r) for k,r in load("anchored")["rows"].items()})
    out = {}
    for w,rows in sessions.items():
        t,g,roster,panel,_ = old.rev.panels(rows)
        scores = {i:list(v) for i,v in panel["linked"].items()}
        cases = []
        for k,r in rows.items():
            if r["edit"] and r["missing"] and r["unmet"]:
                i,j=map(int,k.split("-"))
                cases.append(k)
                scores[i][j] = data["rows"][w+"_"+k]["scores"]["separate"]
        out[w] = dict(mixed=sorted(cases),counts=[
            sum(passed(tr,scores[i]) for i in t if t[i]==tr) for tr in TRACKS])
    return out


def report(data,intervals=True):
    t,g,eligible,panel,flow=reconstruct(data)
    return dict(score(t,g,eligible,panel,intervals),flow=flow,retrospective=development())


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"participant.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("participant_stats"),"Different outcomes")
    print(stats["counts"],stats["flow"],stats["preferred"],stats["priority"])
