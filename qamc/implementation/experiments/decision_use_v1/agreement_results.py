"""Measure whether evidence available before writing can authorize a later correction."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from support_results import load
from confirmation_results import TRACKS,require,passed
import independent_results
import commission_results
import veto_panel
import draft_bundle_results as repaired

LOCK = "1ba6ee3a2f6b815ef6faf5ebe14e3459d34f601e95c089902134fcd66fb1b535"
MODES = ("draft","all","open","direct","linked","flat")


def authorize(row,counts,arm):
    if not row["selected"] or arm=="draft":
        return False
    if not row["closed"] or arm=="all":
        return True
    if arm=="open":
        return False
    return counts["linked" if arm=="flat" else arm]>=2


def run(rows,gates,intervals=True):
    t,g,original = commission_results.baseline()
    old,switched = veto_panel.patched(load("veto"),"new",original)
    ratings = {a:{i:list(v) for i,v in old.items()} for a in ("archive",*MODES)}
    require(set(rows)==set(gates),"Missing agreement count")
    roster,active = {},Counter()
    for key,r in rows.items():
        i,k = map(int,key.split("-"))
        require(i not in switched,"Unauthorised intersection")
        roster[i]="eligible"
        counts = gates[key]
        require(set(counts)=={"direct","linked"} and
                all(type(n) is int and 0<=n<=min(r["selected"],4) for n in counts.values()),
                "Impossible overlap")
        repaired.first.validate(r,t[i])
        for arm in MODES:
            keep = authorize(r,counts,arm)
            active[arm]+=int(keep)
            branch = ("flat" if arm=="flat" else "linked") if keep else "draft"
            ratings[arm][i][k] = r["scores"][branch]
    hits = {a:{i:int(passed(t[i],v)) for i,v in series.items()} for a,series in ratings.items()}
    counts = {a:[sum(v[i] for i,s in t.items() if s==track) for track in TRACKS] for a,v in hits.items()}
    contrasts = {}
    for base in ("archive","draft","open","all","direct","flat"):
        changes = independent_results.contrasts(t,g,hits,roster,"linked",base,intervals)
        changes.update(gained=sorted(i for i in t if hits["linked"][i]>hits[base][i]),
                       lost=sorted(i for i in t if hits["linked"][i]<hits[base][i]))
        contrasts[base] = changes

    def better(base):
        return all(x>=y+(j==2) for j,(x,y) in enumerate(zip(counts["linked"],counts[base],strict=True)))

    return dict(passes=counts,edits=dict(active),contrasts=contrasts,
                beats_flat=better("flat"),beats_direct=better("direct"),
                replicate=better("draft") and better("archive") and better("open"))


def report(data,intervals=True):
    require(data["version"]==LOCK,"Wrong gate")
    panel = repaired.merge(load("draft_link"),load("draft_bundle"))
    repaired.first.report(panel,False,repaired.LOCK)
    personal = load("personal")["rows"]
    for key,counts in data["rows"].items():
        prev = personal[key]
        require(all(n<=prev["added"][a] for a,n in counts.items()), "Missing reader agreement")
    return run(panel["rows"],data["rows"],intervals)


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"agreement.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("agreement_stats"),"Changed effects")
    print(stats["passes"],stats["edits"],stats["replicate"])
