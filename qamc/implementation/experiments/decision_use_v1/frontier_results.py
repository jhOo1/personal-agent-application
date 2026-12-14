"""Verify presentation pairing and recompute the whole-question comparisons offline."""
import argparse
from collections import defaultdict, Counter
from hashlib import sha256
from pathlib import Path
import json

from advice_retest_results import paired, FIELDS
from confirmation_results import DRAWS, SEED, require

LOCK = "74ea1f9a0747beb22677faee780457f2de80bd05feba7a1180a9766069edaa3e"
ROSTER = "feecb4c91ede350ea155b75a164b5d8fc5840243dae3aad2acdaccfef80f2f28"
ARMS = ("v41", "support", "remove", "related", "rank", "narrow")


def validate(data):
    require(data["version"] == LOCK, "Experiment changed")
    rows = data["rows"]
    roster = {r["label"]: {k: r[k] for k in ("question", "positions")} for r in rows}
    packed = json.dumps(roster, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    require(len(rows) == 96 and sha256(packed).hexdigest() == ROSTER, "Different sample")
    questions = defaultdict(list)
    for row in rows:
        questions[row["question"]].append(row)
        require(type(row["dense"]) is bool and set(row["labels"]) in (set(), {"related", "rank"})
                and all(type(x) is bool for x in row["labels"].values()), "Bad decisions")
        require(not row["dense"] or row["labels"], "Missing decisions")
        require(set(row["scores"]) == set(ARMS), "Missing arm")
        for metrics in row["scores"].values():
            require(set(metrics) == set(FIELDS) and all(type(v) is int for v in metrics.values())
                    and 0 <= metrics["Micro"] <= row["positions"] and metrics["Macro"] in (0, 1)
                    and all(metrics[k] in range(6) for k in FIELDS[2:]), "Score out of range")
        names = row["groups"]
        require(set(names) == set(ARMS[1:]) and names["support"] == 0
                and names["remove"] == int(row["dense"]), "Bad packet groups")
        for arm in ("related", "rank"):
            require(names[arm] == int(row["dense"] and not row["labels"][arm]), "Routing drift")
        if row["labels"].get("rank", True):
            require(names["narrow"] == 0, "Removed without veto")
        else:
            require(names["narrow"] in (1, 2) and names["narrow"] <= 1 + row["dense"],
                    "Bad sparse projection")
        used = {}
        for arm in ARMS[1:]:
            require(used.setdefault(names[arm], row["scores"][arm]) == row["scores"][arm],
                    "Unshared scores")
    require(len(questions) == 48, "Incomplete questions")
    for q, entries in questions.items():
        require(len(entries) == 2 and {e["label"].split("-")[0] for e in entries} == {"explicit", "implicit"}
                and entries[0]["positions"] == entries[1]["positions"], "Bad pair")
        if all(r["labels"] for r in entries):
            require(entries[0]["labels"] == entries[1]["labels"], "Different per-question answers")
    return rows


def describe(rows):
    return dict(n=len(rows), positions=sum(r["positions"] for r in rows),
                read=sum(bool(r["labels"]) for r in rows), dense=sum(r["dense"] for r in rows),
                changes={a: sum(r["groups"][a] != 0 for r in rows) for a in ARMS[2:]},
                totals={a: {k: sum(r["scores"][a][k] for r in rows) for k in FIELDS} for a in ARMS})


def report(data):
    rows = validate(data)
    overall = describe(rows)
    parts = {k: describe([r for r in rows if k in r["label"].split("-")])
             for k in ("explicit", "implicit", "multi", "single")}
    versus = {}
    for other in ("v41", "support", "remove", "related", "narrow"):
        pairs = [dict(r, scores={"support": r["scores"]["rank"], "other": r["scores"][other]})
                 for r in rows]
        versus[other] = paired(pairs, "other")
    delta = versus["v41"]
    screen = (delta["Macro"]["ci"][0] > 0 and delta["Micro"]["delta"] >= 0
              and delta["Judge"]["delta"] <= 0 and delta["UPB"]["delta"] <= 0)
    spread = Counter(sum(r["scores"]["rank"]["Macro"] - r["scores"]["v41"]["Macro"]
                         for r in rows if r["question"] == i) for i in range(48))
    return dict(all=overall, split=parts, versus=versus, screen=screen,
                questions_by_net_hits={str(k): v for k, v in sorted(spread.items())},
                draws=DRAWS, seed=SEED)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    print(stats["all"], stats["versus"]["v41"], stats["screen"])
