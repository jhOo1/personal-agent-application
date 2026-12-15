"""Retain strict results at every position whose draft review parsed on the first pass."""
from argparse import ArgumentParser
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import draft_link_results as first
from confirmation_results import require
from support_results import load

LOCK = "ab41b8efc55901a506a7f3b9cc106b9c0a626e0534971095d8a94412477a1526"


def merge(initial,update):
    require(set(update)=={"rows","version"} and update["version"]==LOCK,"Unknown decoder")
    rejected = {k for k,r in initial["rows"].items() if not r["valid"]}
    require(set(update["rows"])==rejected,"Not every rejected receipt was reviewed")
    for k,r in update["rows"].items():
        base = initial["rows"][k]
        require(r["closed"]==base["closed"] and r["scores"]["draft"]==base["scores"]["draft"],
                "Different first draft")
        require(r==base or r["selected"]>0, "No new authorized link")
    return dict(version=LOCK,rows={**initial["rows"],**update["rows"]})


def report(update):
    initial = load("draft_link")
    first.report(initial,False)
    data = merge(initial,update)
    return dict(restored=sum(r["valid"] for r in update["rows"].values()),
                rejected=len(update["rows"]),panel=first.report(data,lock=LOCK))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path,nargs="?",default=HERE/"draft_bundle.json")
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=1)+"\n",encoding="utf8",newline="\n")
    else:
        require(stats==load("draft_bundle_stats"),"Changed outcomes")
    print(stats["restored"],stats["rejected"],stats["panel"]["passes"])
    print(stats["panel"]["positions"],stats["panel"]["proceed"])
