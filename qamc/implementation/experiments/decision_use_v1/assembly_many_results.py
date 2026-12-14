"""Recompute every two-history pair while keeping the catalog as the independent design unit."""
from argparse import ArgumentParser
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import assembly_many
from assembly_design import ARMS, choose, parse
from confirmation_results import require

LOCK = "08bf44329e77b00c62fb8726594ad4330039584fd9bc470401312024facf4e9e"


def score(menu, row, arm):
    profiles = row["profiles"]
    public = [row["seed"], profiles[0]["outputs"]["public"]]
    proposals = [p["outputs"][arm] for p in profiles]
    choices = [choose(menu, (row["seed"], p), j) for j,p in enumerate(proposals)]
    best = menu["optimal"]
    hits = [c == optimum for c, optimum in zip(choices, best, strict=True)]
    found = [p == list(opt) and p not in public for p,opt in zip(proposals, best, strict=True)]
    tally = Counter(solved=sum(hits), added=sum(found), invalid=proposals.count(None),
                    repeated=sum(p is not None and p == row["seed"] for p in proposals),
                    incompatible=sum(p is not None and tuple(p) not in menu["prices"] for p in proposals))
    for x,y in combinations(range(6),2):
        same = best[x] == best[y]
        kind = "shared" if same else "different"
        tally[kind+"_pairs"] += 1
        tally[kind+"_both_correct"] += int(hits[x] and hits[y])
        tally[kind+"_same_output"] += int(choices[x] is not None and choices[x] == choices[y])
        if same:
            tally["shared_missing_public"] += int(list(best[x]) not in public)
            tally["shared_both_added"] += int(found[x] and found[y])
            tally["shared_one_added"] += int(found[x] != found[y])
    return dict(tally)


def report(data):
    panels = dict(assembly_many.menus())
    require(data["version"] == LOCK and set(data["rows"]) == set(panels) and len(panels) == 8,
            "Catalog change")
    view_counts = Counter()
    details = {}
    for key, menu in panels.items():
        row = data["rows"][key]
        people = row["profiles"]
        require(len(people) == 6, "Missing guest")
        require(sorted(Counter(menu["optimal"]).values()) == [2,2,2], "Unbalanced catalog")
        for p in people:
            require(set(p["outputs"]) == set(ARMS) and type(p["fallback"]) is bool and
                    set(p["visible"]) <= {"M0", "M1"} and not (p["fallback"] and p["visible"]),
                    "Invalid profile")
            for x in [row["seed"], *p["outputs"].values()]:
                require(x is None or parse(menu, json.dumps(x)) == x, "Invalid proposal")
            public = people[0]["outputs"]["public"]
            require(p["outputs"]["public"] == public, "Different public requests")
            if not p["visible"]:
                require(p["outputs"]["compiled"] == public, "Unshared empty view")
            view_counts["guest"] += int(menu["owner"] in p["visible"])
            view_counts["organizer"] += int(bool(set(p["visible"]) - {menu["owner"]}))
            view_counts["fallback"] += int(p["fallback"])
        details[key] = {a:score(menu, row, a) for a in ARMS}

    totals = {}
    for arm in ARMS:
        t = Counter()
        for x in details.values():
            t.update(x[arm])
        require(t["shared_pairs"] == 24 and t["different_pairs"] == 96 and
                t["shared_missing_public"] >= 8, "Unbalanced pairs")
        totals[arm] = dict(t)
    against = {}
    for a in ("public", "raw"):
        gains = [v["compiled"]["solved"] - v[a]["solved"] for v in details.values()]
        against[a] = dict(better=sum(x > 0 for x in gains), same=sum(x == 0 for x in gains),
                          worse=sum(x < 0 for x in gains))
    return dict(all=totals, visibility=dict(view_counts), catalogs=details, versus=against)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    print(stats["all"], stats["visibility"], stats["versus"])
