"""Reconstruct paired full-task effects of draft review from public per-position ratings."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[1]/"src")]
from confirmation_results import TRACKS, SEED, DRAWS, passed, require
from support_results import load
from qamc.draft_link import OPERATIONS
from independent_results import contrasts
import commission_results
import veto_panel
import owner_results

LOCK = "b55ea78d8de21d3603f593cf8b9a79cdc0e564d116141100742679caf5f9f76a"
ARMS = ("draft","flat","linked")


def validate(r, track):
    require(set(r)=={"valid","operations","closed","new","selected","same","scores"},
            "Unexpected fields")
    require(type(r["valid"]) is bool and type(r["closed"]) is bool and
            type(r["new"]) is int and type(r["selected"]) is int and
            0<=r["new"]<=r["selected"]<=6 and (not r["closed"] or r["new"]==r["selected"]),
            "Invalid source counts")
    ops = r["operations"]
    require(isinstance(ops,list) and len(ops)<=4 and all(op in OPERATIONS for op in ops)
            and bool(r["selected"])==bool(ops) and (r["valid"] or not ops), "Invalid operations")
    require(set(r["scores"])==set(ARMS) and set(r["same"])==set(ARMS[1:]), "Missing arm")
    for arm,s in r["scores"].items():
        require(type(s) is int and 1<=s<=(3 if track==TRACKS[2] else 5), "Out of scale")
        if arm!="draft":
            same = r["same"][arm]
            require(type(same) is bool and (same or ops) and
                    (not same or s==r["scores"]["draft"]), "Inconsistent rewrite")
    if not r["valid"]:
        return "invalid"
    if not ops:
        return "idle"
    if r["closed"]:
        return "reopen"
    return "extend" if r["new"] else "visible"


def report(data, intervals=True, lock=LOCK):
    rows = data["rows"]
    digest = sha256(json.dumps(sorted(rows),separators=(",",":")).encode()).hexdigest()
    require(set(data)=={"version","rows"} and data["version"]==lock and
            digest==owner_results.KEYS, "Unmatched trial")
    tracks,groups,source = commission_results.baseline()
    base,switched = veto_panel.patched(load("veto"),"new",source)
    scores = {a:{i:list(x) for i,x in base.items()} for a in ("archive",*ARMS)}
    changes, counts, ops, rewritten = defaultdict(set), defaultdict(Counter), Counter(), Counter()
    for label,r in rows.items():
        i,k = map(int,label.split("-"))
        require(i not in switched and tracks[i]!=TRACKS[1],"Overlapping routes")
        mode = validate(r,tracks[i])
        counts[tracks[i]][mode] += 1
        changes[i].add(mode)
        ops.update(r["operations"])
        for a,v in r["scores"].items():
            scores[a][i][k] = v
            if a!="draft":
                rewritten[a]+=int(not r["same"][a])
    require(len(changes)==119 and [sum(counts[t].values()) for t in TRACKS]==[120,0,60],
            "Roster changed")
    active = {i:"+".join(sorted(modes)) for i,modes in changes.items()}
    hits = {a:{i:int(passed(tracks[i],rs)) for i,rs in by_id.items()} for a,by_id in scores.items()}
    totals = {a:[sum(v[i] for i,t in tracks.items() if t==s) for s in TRACKS] for a,v in hits.items()}
    require(totals["archive"]==[200,179,93],"Archived policy changed")
    comparisons = {}
    for a,b in (("draft","archive"),("flat","draft"),("linked","draft"),
                ("linked","flat"),("flat","archive"),("linked","archive")):
        change = contrasts(tracks,groups,hits,active,a,b,intervals)
        change.update(gained=sorted(i for i in tracks if hits[a][i]>hits[b][i]),
                      lost=sorted(i for i in tracks if hits[a][i]<hits[b][i]))
        comparisons[a+"_"+b] = change

    def better(a,b):
        return all(x >= y + (j==2) for j,(x,y) in enumerate(zip(totals[a],totals[b],strict=True)))
    proceed = {a:better(a,"draft") and better(a,"archive") for a in ARMS[1:]}
    return dict(passes=totals,means={a:round((x+y+2*z)/6,4) for a,(x,y,z) in totals.items()},
                comparisons=comparisons, positions={k:dict(v) for k,v in counts.items()},
                operations=dict(ops),rewritten=dict(rewritten),proceed=proceed,
                beats_flat=better("linked","flat"),draws=DRAWS if intervals else 0,seed=SEED)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"draft_link.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("draft_link_stats"),"Result changed")
    print(stats["passes"],stats["proceed"],stats["beats_flat"])
    print(stats["positions"])
