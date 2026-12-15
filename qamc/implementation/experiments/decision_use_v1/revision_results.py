"""Verify fresh drafts and score the permission policy independently of its discovery replay."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parents[1]/"src")]
import commission_results as original
import independent_results
import agreement_results as agreement
import veto_panel
from support_results import load
from confirmation_results import TRACKS,SEED,DRAWS,require,passed
from qamc import revision_scope as policy

LOCK = "cc62e4bab5860144fb378ffc211ca79c2fb2398c36011f7a4019e592a2907ac3"
KEYS = "4955c7bb41878f3bde00e7b3c4b558d88880fe633879912758b387ff816031fe"
ARMS = ("draft","flat","linked")


def validate(r,*,fresh=True):
    flags = {"missing","unmet","closed","valid","edit"}
    fields = flags | {"selected","overlap"}
    require(set(r)==(fields | {"scores"} if fresh else fields) and
            all(type(r[k]) is bool for k in flags),"Bad decision")
    require(type(r["selected"]) is int and type(r["overlap"]) is int and
            0<=r["overlap"]<=min(4,r["selected"]) and r["selected"]<=6,"Impossible counts")
    require((not r["selected"] or r["valid"]) and (r["selected"] or
            not (r["missing"] or r["unmet"])),"No valid source")
    require((not r["closed"] or not r["unmet"]) and
            (not r["overlap"] or r["closed"] and r["missing"]),"Improper reopening")
    require(policy.authorize(r,r["overlap"])==r["edit"],"Unwarranted edit")
    if fresh:
        require(set(r["scores"])==set(ARMS) and all(type(s) is int for s in r["scores"].values())
                and (r["edit"] or len(set(r["scores"].values()))==1),"Missing or changed grade")


def check(data,fresh=True):
    rows = data["rows"]
    require(data["version"]==LOCK and set(data)=={"version","rows"} and
            sha256(json.dumps(sorted(rows),separators=(",",":")).encode()).hexdigest()==KEYS,
            "Different positions")
    for r in rows.values():
        validate(r,fresh=fresh)
    return rows


def discovery():
    rows = check(load("revision_discovery"),False)
    data = agreement.repaired.merge(load("draft_link"),load("draft_bundle"))["rows"]
    independent = load("agreement")["rows"]
    restored = {}
    for k,r in rows.items():
        saved = data[k]
        require(all(saved[f]==r[f] for f in ("selected","closed","valid")) and
                (not (r["closed"] and r["missing"]) or r["overlap"]==independent[k]["linked"]),
                "Discovery link mismatch")
        scores = saved["scores"]
        restored[k] = dict(r,scores=scores if r["edit"] else dict.fromkeys(ARMS,scores["draft"]))
    return restored


def panels(rows):
    t,g,base = original.baseline()
    current,modified = veto_panel.patched(load("veto"),"new",base)
    by_arm = {a:{i:list(v) for i,v in current.items()} for a in ("archive",*ARMS,"open")}
    roster,types = {},Counter()
    for k,r in rows.items():
        i,j = map(int,k.split("-"))
        require(i not in modified and t[i]!=TRACKS[1],"Overlap with prior writing or restraint")
        roster[i]="eligible"
        if r["edit"]:
            tag = "reopen" if r["closed"] else ("both" if r["missing"] and r["unmet"]
                  else "missing" if r["missing"] else "unmet")
        else:
            tag = "idle" if r["valid"] else "invalid"
        types[tag]+=1
        for a,s in r["scores"].items():
            by_arm[a][i][j]=s
        by_arm["open"][i][j]=r["scores"]["draft" if r["closed"] else "linked"]
    require(len(roster)==119 and len(rows)==180,"Different eligibility")
    return t,g,roster,by_arm,types


def wave(rows,intervals):
    t,g,roster,results,types = panels(rows)
    hits = {a:{i:int(passed(t[i],scores)) for i,scores in series.items()} for a,series in results.items()}
    counts = {a:[sum(hit[i] for i in t if t[i]==tr) for tr in TRACKS] for a,hit in hits.items()}
    require(counts["archive"]==[200,179,93],"Different incumbent")
    comparison = {}
    for control in ("draft","archive","flat","open"):
        v = independent_results.contrasts(t,g,hits,roster,"linked",control,intervals)
        v.update(gained=sorted(i for i in t if hits["linked"][i]>hits[control][i]),
                 lost=sorted(i for i in t if hits["linked"][i]<hits[control][i]))
        comparison[control] = v

    def beats(arm):
        return all(x>=y+(j==2) for j,(x,y) in enumerate(zip(counts["linked"],counts[arm],strict=True)))

    return dict(passes=counts,means={a:round((x+y+2*z)/6,4) for a,(x,y,z) in counts.items()},
                comparisons=comparison,types=dict(types),edits=sum(r["edit"] for r in rows.values()),
                advance=beats("archive") and beats("draft"),beats_flat=beats("flat"),
                beats_open=beats("open"))


def report(data,intervals=True):
    first,fresh = discovery(),check(data)
    require(all(first[k]["closed"]==fresh[k]["closed"] for k in first),"Different writer input")
    a,b = ({k for k,r in wave_rows.items() if r["edit"]} for wave_rows in (first,fresh))
    old = wave(first,False)
    require(old["edits"]==38 and old["passes"]["linked"]==[200,179,98],"Discovery result changed")
    return dict(discovery=old,replication=wave(fresh,intervals),
                overlap=dict(both=len(a&b),either=len(a|b),first=len(a),fresh=len(b)),
                resamples=DRAWS if intervals else 0,seed=SEED)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"revision.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("revision_stats"),"Changed outcomes")
    print(stats["replication"]["passes"],stats["overlap"],stats["replication"]["advance"])
