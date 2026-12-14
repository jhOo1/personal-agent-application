"""Compare recipient-preserving compression and trimming without content resampling."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirmation_results import DRAWS, require
from focus_results import check_signals, load, FIELDS, paired

LOCK = "49db617f638bb205423ea9e3cffe0705ace29ad2589a3ea9c618ea4050da07a4"
ARMS = ("v41", "together", "trim", "keep")


def align(data):
    require(data["version"] == LOCK and data["panel"] in ("pilot","extension"),"Protocol drift")
    pilot = data["panel"] == "pilot"
    parent = ({r["i"]:r["results"] for r in load("joint_edit")["cases"]} if pilot else
              {r["i"]:r for r in load("letter_extend")["cases"]})
    first = {r["i"]:r for r in load("letter_panel")["rows"] if r["draw"] == 1}
    n = 16 if pilot else 62
    require(len(data["rows"]) == len(parent) == n and {r["i"] for r in data["rows"]} == set(parent),
            "Missing or duplicated input")
    rows = []
    for r in sorted(data["rows"],key=lambda r:r["i"]):
        require(set(r) == {"i","assignment","trim","keep"},"Unexpected arm")
        old = parent[r["i"]]
        ref = first[r["i"]]
        require(ref["task"] == r["assignment"] and ref["profile"] in (1,7), "Wrong task")
        row = dict(r,profile=ref["profile"],v41=old["v41"],together=old["together"])
        for a in ARMS:
            check_signals(row[a], row["profile"])
        for a,kind in (("v41","original"),("together","final")):
            require([row[a][k] for k in ("joint","completeness","applied","misuse")] == ref[kind][:4],
                    "Wrong pairing")
        rows.append(row)
    require(len({r["assignment"] for r in rows})*2 == n and
            len({(r["assignment"],r["profile"]) for r in rows}) == n, "Unpaired assignment")
    return rows


def describe(rows):
    return {a:dict({k:sum(r[a].get(k,0) for r in rows) for k in FIELDS},
                   median_words=median(r[a]["length"] for r in rows),
                   full_lost=sum(r["v41"]["full"] and not r[a]["full"] for r in rows),
                   full_gained=sum(r[a]["full"] and not r["v41"]["full"] for r in rows))
            for a in ARMS}


def report(data):
    rows = align(data)
    totals = describe(rows)
    split = {str(k):describe([r for r in rows if r["profile"]==k]) for k in (1,7)}
    contrasts, screen = {}, {}
    for a in ("trim","keep"):
        contrasts[a] = {b:paired(rows,a,b,"joint") for b in ARMS[:ARMS.index(a)]}
        allowed = (totals[a]["full"] >= totals["v41"]["full"] and
                   totals[a]["misuse"] <= totals["v41"]["misuse"])
        diff = contrasts[a]["together"]
        if data["panel"] == "pilot":
            screen[a] = allowed and diff["pp"] > 0 and split["1"][a]["joint"] >= 2
        else:
            screen[a] = allowed and diff["ci_pp"][0] > 0
    return dict(panel=data["panel"],n=len(rows),totals=totals,profiles=split,comparisons=contrasts,
                screen=screen,advance=any(screen.values()),draws=DRAWS,
                attribution=data["panel"]=="extension" and screen["keep"] and
                contrasts["keep"]["trim"]["ci_pp"][0] > 0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--check",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(stats == json.loads(args.check.read_bytes()), "Changed statistics")
    print(stats["totals"],stats["screen"])
