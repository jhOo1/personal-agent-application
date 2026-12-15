"""Rebuild fixed-draft interventions from ratings and verify the unchanged answers."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision_results as original
from support_results import load
from confirmation_results import require, passed, TRACKS, SEED, DRAWS

LOCK = "47bb6c03838bd1e15671046ffc0437ab3f0f6a6bc5e4f3d41d5387eeedebddf5"
ARMS = ("draft","existing","flat","linked")


def check(row):
    base = {k:v for k,v in row.items() if k not in ("groups","scores","retained")}
    original.validate(base,fresh=False)
    saved,groups,scores = row["retained"],row["groups"],row["scores"]
    require(type(saved) is int and 0<=saved<=row["selected"] and
            (not row["closed"] or not saved) and
            (not row["missing"] or saved<row["selected"]),"Impossible exposure")
    require(set(scores)==set(groups)==set(ARMS) and all(type(x) is int for x in scores.values()),
            "Missing grades")
    linked = {}
    for arm in ARMS:
        idx = groups[arm]
        require(type(idx) is int and 0<=idx<=len(linked) and
                linked.setdefault(idx,scores[arm])==scores[arm],"Resampled grade")
    require((row["edit"] or len(linked)==1) and
            (saved<row["selected"] or groups["existing"]==groups["flat"]),
            "Unchanged writer resampled")
    return dict(base,scores={a:scores[a] for a in original.ARMS})


def recover(data):
    rows = data["rows"]
    require(set(data)=={"version","rows"} and data["version"]==LOCK and
            sha256(json.dumps(sorted(rows),separators=(",",":")).encode()).hexdigest()==original.KEYS,
            "Different assignment set")
    t,g,roster,by_arm,types = original.panels({k:check(r) for k,r in rows.items()})
    require(by_arm["draft"]==by_arm.pop("archive"),"First delivery changed")
    by_arm["existing"] = {i:list(s) for i,s in by_arm["draft"].items()}
    info = Counter()
    for k,row in rows.items():
        i,slot = map(int,k.split("-"))
        by_arm["existing"][i][slot] = row["scores"]["existing"]
        if row["edit"]:
            info["edited"] += 1
            info["new_evidence"] += int(row["retained"]<row["selected"])
            for a in ARMS[1:]:
                info["text_changed_"+a] += int(row["groups"][a]!=0)
    return t,g,roster,by_arm,dict(types),dict(info)


def report(data,intervals=True):
    t,g,roster,by_arm,types,info = recover(data)
    hits = {a:{i:int(passed(t[i],s)) for i,s in panel.items()} for a,panel in by_arm.items()}
    counts = {a:[sum(v for i,v in h.items() if t[i]==tr) for tr in TRACKS] for a,h in hits.items()}
    require(counts["draft"]==[200,179,93],"Wrong comparison")
    diffs = {}
    for a,b in (("linked","draft"),("flat","draft"),("existing","draft"),
                ("linked","flat"),("flat","existing"),("linked","open")):
        result = original.independent_results.contrasts(t,g,hits,roster,a,b,intervals)
        result.update(gained=sorted(i for i in t if hits[a][i]>hits[b][i]),
                      lost=sorted(i for i in t if hits[a][i]<hits[b][i]))
        diffs[a+"_"+b] = result
    earlier = original.report(load("revision"),False)
    common = set(diffs["linked_draft"]["gained"])
    overlap = []
    for wave in ("discovery","replication"):
        pair = earlier[wave]["comparisons"]["draft"]
        overlap.append(sorted(set(pair["gained"]) & common))
    def improves(a,b):
        return all(x>=y+(j==2) for j,(x,y) in enumerate(zip(counts[a],counts[b],strict=True)))
    return dict(counts=counts,means={a:round((x+y+2*z)/6,4) for a,(x,y,z) in counts.items()},
                differences=diffs,types=types,inputs=info,common_gains=sorted(set.intersection(
                    *(set(v) for v in overlap))),overlap=overlap,review=improves("linked","draft"),
                leads_bu=counts["linked"][2]>97,evidence=improves("flat","existing"),
                links=improves("linked","flat"),seed=SEED,draws=DRAWS if intervals else 0)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"anchored.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("anchored_stats"),"Changed outcomes")
    print(stats["counts"],stats["inputs"],stats["review"],stats["common_gains"])
