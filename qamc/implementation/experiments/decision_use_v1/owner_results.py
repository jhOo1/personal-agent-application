"""Reconstruct owner-gated writer choices on the previous draw and a fresh matched draw."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import TRACKS, require, passed
from support_results import load
import inquiry_results as trial
import commission_results as writing
import veto_panel

LOCK = "22a2f95e5ae572f29b891d9f82d95666e8ed1d4b92f1cb7f38a81ea119bba0b6"
KEYS = "4955c7bb41878f3bde00e7b3c4b558d88880fe633879912758b387ff816031fe"


def selected(mask, arm):
    if arm == "repeat":
        return arm
    mode = arm.removeprefix("owned_")
    if arm == mode or mask[mode]:
        return mode
    return "repeat"


def analyze(rows, gates, eligible):
    require(set(gates)==set(rows),"Mismatched lookup decisions")
    tracks, _, original = writing.baseline()
    current, switched = veto_panel.patched(load("veto"), "new", original)
    roster = set()
    for k,r in rows.items():
        m = gates[k]
        require(set(m) == set(trial.READS) and all(type(x) is bool for x in m.values()),
                "Missing ownership flag")
        if k not in eligible:
            require(not any(m.values()), "Change outside eligible set")
            continue
        require(all(not m[a] or r["added"][a] for a in m), "Empty addition")
        roster.add(int(k.split("-")[0]))
    require(not roster.intersection(switched) and all(tracks[i]!=TRACKS[1] for i in roster),
            "Unexpected overlap")
    results = {}
    arms = ("repeat","generic","specific","owned_generic","owned_specific")
    counts = {a:0 for a in arms}
    for arm in ("previous",*arms, "deploy_generic", "deploy_specific"):
        scores = {i:list(v) for i,v in current.items()}
        if arm != "previous":
            for k in eligible:
                r = rows[k]
                if not r["scores"]:
                    continue
                i,slot = map(int,k.split("-"))
                source = selected(gates[k],arm.replace("deploy_", "owned_"))
                if arm.startswith("deploy_"):
                    if source == "repeat":
                        continue
                elif r["added"].get(source,0):
                    counts[arm] += 1
                scores[i][slot] = r["scores"][source]
        results[arm] = {i for i,v in scores.items() if passed(tracks[i],v)}
    report = {}
    for arm,good in results.items():
        ref = "previous" if arm.startswith("deploy_") or arm == "previous" else "repeat"
        total = [sum(tracks[i]==t for i in good) for t in TRACKS]
        report[arm] = dict(passes=total, mean=round((total[0]+total[1]+2*total[2])/6,4),
                           gained=sorted(good-results[ref]), lost=sorted(results[ref]-good))
    def better(a,b):
        return all(x >= y + (index==2) for index,(x,y) in enumerate(
            zip(report[a]["passes"],report[b]["passes"],strict=True)))
    return dict(scores=report,positions=len(eligible),tasks=len(roster),changes=counts,
                refreshed=sum(bool(rows[k]["scores"]) for k in eligible),
                proceed=better("owned_specific","repeat") and better("deploy_specific","previous"),
                beats_generic=better("owned_specific","owned_generic"))


def stability(old, data, eligible):
    """Count positive overlap. Agreement on many inactive positions can mask churn."""
    result = {}
    measures = {"question":lambda r,m:bool(r["questions"]),
                "specific":lambda r,m:bool(r["added"]["specific"]),
                "owned_specific":lambda r,m:m["specific"],
                "owned_generic":lambda r,m:m["generic"]}
    for name,accept in measures.items():
        first = {k for k in eligible if accept(old[k],data["old"][k])}
        fresh = {k for k in eligible if accept(data["rows"][k],data["fresh"][k])}
        result[name] = dict(first=len(first),fresh=len(fresh),both=len(first & fresh),
                            either=len(first | fresh),neither=len(eligible - (first | fresh)))
    return result


def report(data):
    eligible = set(data["rows"])
    require(data["version"]==LOCK and len(eligible)==180 and
            sha256(json.dumps(sorted(eligible),separators=(",",":")).encode()).hexdigest()==KEYS,
            "Different assignments")
    old = {**load("inquiry")["rows"],**load("inquiry_format")["rows"]}
    trial.accounting(dict(version=LOCK,rows=old),expected=LOCK)
    trial.accounting(dict(version=LOCK,rows={**old,**data["rows"]}),expected=LOCK)
    first = analyze(old,data["old"],eligible)
    fresh = analyze(data["rows"],data["fresh"],eligible)
    return dict(first=first, fresh=fresh, overlap=stability(old,data,eligible),
                proceed=first["proceed"] and fresh["proceed"],
                beats_generic=first["beats_generic"] and fresh["beats_generic"])


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("ledger",type=Path,nargs="?",default=HERE/"owner.json")
    parser.add_argument("--save",type=Path)
    args=parser.parse_args()
    result=report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(result,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(result==load("owner_stats"), "Changed deployments")
    print(result["fresh"], result["proceed"], result["beats_generic"])
