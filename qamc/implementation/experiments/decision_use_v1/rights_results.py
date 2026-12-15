"""Reconstruct three permission contrasts on the same authorized edits."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anchored_results as fixed
from confirmation_results import require, passed, TRACKS, SEED, DRAWS
from support_results import load

rev = fixed.original
LOCK = "57ca482bfa9de66ddeb5823be3d873dfede0795c7b16f06ee145a91942ffd53c"
EXPECTED = {"discovery": [38,21,25], "fresh": [35,24,28], "fixed": [36,22,25]}
ARMS = ("bundle","local","separate")


def check(row, prior):
    require(set(row)=={"groups","scores"} and
            set(row["groups"])==set(row["scores"])==set(ARMS),"Missing arms")
    g,s = row["groups"],row["scores"]
    require(all(type(i) is int and -1<=i<=2 for i in g.values()) and g["bundle"]==0 and
            {j for j in g.values() if j>=0}==set(range(max(g.values())+1)) and
            (g["local"]==-1)==(g["separate"]==-1),"Invalid writer groups")
    require((g["local"]!=g["separate"])==prior["unmet"],"Changed without a constraint")
    grades = {-1:prior["scores"]["draft"],0:prior["scores"]["linked"]}
    for a in ARMS:
        require(type(s[a]) is int and grades.setdefault(g[a],s[a])==s[a],
                "Inconsistent grade for shared writer input")
    return g,s


def compare(t,g,roster,panels,intervals):
    hits = {a:{i:int(passed(t[i],s)) for i,s in panel.items()} for a,panel in panels.items()}
    counts = {a:[sum(h[i] for i in t if t[i]==tr) for tr in TRACKS] for a,h in hits.items()}
    require(counts["archive"]==[200,179,93],"Different candidate")
    changes = {}
    for a,b in (("bundle","draft"),("local","draft"),("separate","draft"),
                ("separate","bundle"),("separate","local"),("local","bundle")):
        result = rev.independent_results.contrasts(t,g,hits,roster,a,b,
                                                   intervals and (a,b)==("separate","draft"))
        result.update(gained=sorted(i for i in t if hits[a][i]>hits[b][i]),
                      lost=sorted(i for i in t if hits[a][i]<hits[b][i]))
        changes[a+"_"+b] = result
    def improves(a):
        return all(x>=y+(n==2) for n,(x,y) in enumerate(zip(counts[a],counts["draft"],strict=True)))
    return dict(counts=counts,means={a:round((x+y+2*z)/6,4) for a,(x,y,z) in counts.items()},
                differences=changes,improves={a:improves(a) for a in ARMS})


def report(data,intervals=True):
    require(set(data)=={"version","rows"} and data["version"]==LOCK,"Wrong policy")
    archived = load("anchored")
    fixed.recover(archived)
    sessions = {"discovery":rev.discovery(),"fresh":rev.check(load("revision")),
                "fixed":{k:fixed.check(r) for k,r in archived["rows"].items()}}
    require(set(data["rows"])=={w+"_"+k for w,rows in sessions.items()
                                for k,r in rows.items() if r["edit"]},"Wrong assignments")
    result = {}
    for w,rows in sessions.items():
        t,g,roster,panel,_ = rev.panels(rows)
        current = {a:panel[a] for a in ("archive","draft")}
        for a in ARMS:
            current[a] = {i:list(v) for i,v in panel["linked"].items()}
        edits = local = separate = switches = declined = 0
        for k,r in rows.items():
            if not r["edit"]:
                continue
            i,j = map(int,k.split("-"))
            groups,scores = check(data["rows"][w+"_"+k],r)
            edits += 1
            local += int(groups["local"]!=0)
            separate += int(groups["separate"]!=0)
            switches += int(groups["separate"]!=groups["local"])
            declined += int(groups["local"]==-1)
            for a in ARMS:
                current[a][i][j] = scores[a]
        require([edits,local,separate]==EXPECTED[w],"Unexpected number of inputs")
        result[w] = compare(t,g,roster,current,intervals)
        result[w]["flow"] = dict(edits=edits,local=local,separate=separate,
                                 switches=switches,declined=declined)
    archived_counts = result["fixed"]["counts"]
    require(archived_counts["draft"]==archived_counts["archive"],"Different original")
    def qualifies(a):
        x,y,z = archived_counts[a]
        return all(r["improves"][a] for r in result.values()) and x==200 and y>=179 and (
            z>97 and z>=archived_counts["bundle"][2])
    return dict(waves=result,advance=qualifies("separate"),local_check=qualifies("local"),
                seed=SEED,draws=DRAWS if intervals else 0)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"rights.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("rights_stats"),"Changed outcomes")
    for wave,v in stats["waves"].items():
        print(wave,v["counts"],v["flow"])
    print("advance",stats["advance"],"local",stats["local_check"])
