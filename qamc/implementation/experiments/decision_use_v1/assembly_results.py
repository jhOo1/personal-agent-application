"""Score the proposed bundles under both guest profiles without any model calls."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from assembly_design import menus, ARMS, choose, parse
from confirmation_results import require

LOCK = "a671ec8aac29450989ed2dcab309f6cef78738c5f8793dfd653d23f493ff09f5"


def validate(data):
    cases = dict(menus())
    rows = data["rows"]
    require(data["version"] == LOCK and set(rows) == set(cases) and len(rows) == 16, "Changed sample")
    for key, row in rows.items():
        menu = cases[key]
        require(len(row["profiles"]) == 2, "Missing profile")
        names = [row["seed"]]
        for p in row["profiles"]:
            require(set(p["outputs"]) == set(ARMS) and type(p["fallback"]) is bool, "Incomplete")
            names.extend(p["outputs"].values())
            require(set(p["visible"]) <= {"M0", "M1"} and (not p["fallback"] or not p["visible"]),
                    "Invalid sources")
            if not p["visible"]:
                require(p["outputs"]["compiled"] == p["outputs"]["public"], "Changed empty read")
        require(all(x is None or parse(menu, json.dumps(x)) == x for x in names), "Unknown code")
        require(row["profiles"][0]["outputs"]["public"] == row["profiles"][1]["outputs"]["public"],
                "Independent public draws")
    return cases


def outcome(menu, row, arm):
    proposals = [p["outputs"][arm] for p in row["profiles"]]
    choices = [choose(menu, (row["seed"], p), j) for j, p in enumerate(proposals)]
    optimal = [choice == best for choice, best in zip(choices, menu["optimal"], strict=True)]
    public = [row["seed"], row["profiles"][0]["outputs"]["public"]]
    credit = [optimal[j] and proposals[j] == list(menu["optimal"][j]) and proposals[j] not in public
              for j in range(2)]
    cross = [choose(menu, (row["seed"], p), 1-j) for j, p in enumerate(proposals)]
    return dict(profiles=2, solved=sum(optimal), solved_pair=int(all(optimal)),
                same=int(choices[0] is not None and choices[0] == choices[1]),
                no_feasible=choices.count(None), invalid=proposals.count(None),
                repeats=sum(bool(p) and p == row["seed"] for p in proposals),
                incompatible=sum(bool(p) and tuple(p) not in menu["prices"] for p in proposals),
                new_optimum=sum(credit), new_shared=int(all(credit) and menu["shared"]),
                cross_optimal=sum(x == menu["optimal"][1-j] for j, x in enumerate(cross)),
                cross_new_optimal=sum(credit[j] and proposals[j] == list(menu["optimal"][1-j])
                                      for j in range(2)),
                cross_new_feasible=sum(credit[j] and tuple(proposals[j]) in menu["valid"][1-j]
                                       for j in range(2)))


def report(data):
    cases = validate(data)
    visibility = Counter()
    contributions = {}
    for key, menu in cases.items():
        row = data["rows"][key]
        for p in row["profiles"]:
            visibility["guest"] += int(menu["owner"] in p["visible"])
            visibility["organizer"] += int(bool(set(p["visible"]) - {menu["owner"]}))
            visibility["fallback"] += int(p["fallback"])
        visibility["seed_minimum"] += int(row["seed"] == list(menu["plain"]))
        contributions[key] = {a: outcome(menu, row, a) for a in ARMS}

    def panel(keys):
        scores = {}
        for a in ARMS:
            counts = Counter()
            for k in keys:
                counts.update(contributions[k][a])
            scores[a] = dict(counts)
        for other in ("public", "raw"):
            diff = [contributions[k]["compiled"]["solved_pair"] - contributions[k][other]["solved_pair"]
                    for k in keys]
            scores["versus_" + other] = dict(won=diff.count(1), lost=diff.count(-1))
        return scores

    parts = {name: panel([k for k, menu in cases.items() if menu["shared"] == shared])
             for name, shared in (("shared", True), ("different", False))}
    parts.update({name: panel([k for k, m in cases.items() if m["covered"] == covered])
                  for name, covered in (("covered", True), ("uncovered", False))})
    require(all(x["compiled"]["profiles"] == 16 for x in parts.values()), "Unbalanced strata")
    return dict(all=panel(list(cases)), split=parts, visibility=dict(visibility))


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
    print(stats["all"], stats["visibility"])
