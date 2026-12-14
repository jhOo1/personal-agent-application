"""Check the new edits against each paired first-round message without API access."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median

from confirmation_results import DRAWS, require
from letter_extend_results import paired, FIELDS
from support_results import load

LOCK = "53de2de863e66b9f01e85d4931767a533d3c503195f552e3137faad8de25b22d"
ARMS = ("v41", "together", "trim", "action")


def check_signals(record, profile):
    signals = ["brevity", "emphasis"] + (["tone"] if profile == 7 else [])
    require(set(record) == (set(FIELDS) - {"tone"}) | set(signals) | {"length"}, "Fields changed")
    require(all(type(v) is int for v in record.values())
            and all(record[k] in (0,1) for k in signals)
            and record["applied"] == sum(record[k] for k in signals)
            and record["misuse"] in range(6 - len(signals))
            and 1 <= record["completeness"] <= 5 and record["length"] > 0,
            "Invalid ratings")
    require(record["full"] == int(record["completeness"] == 5) and
            record["joint"] == int(record["applied"] == len(signals) and
                                   not record["misuse"] and record["full"]), "Wrong endpoint")


def align(data):
    require(data["version"] == LOCK and data["panel"] in ("pilot", "extension"), "Changed comparison")
    if data["panel"] == "pilot":
        parent = {r["i"]: r["results"] for r in load("joint_edit")["cases"]}
        n = 16
    else:
        parent = {r["i"]: r for r in load("letter_extend")["cases"]}
        n = 62
    original = {r["i"]: r for r in load("letter_panel")["rows"] if r["draw"] == 1}
    rows = []
    require(len(parent) == len(data["rows"]) == n and {r["i"] for r in data["rows"]} == set(parent),
            "Different messages")
    for item in data["rows"]:
        ref, old = original[item["i"]], parent[item["i"]]
        require(ref["task"] == item["assignment"] and ref["profile"] in (1,7), "Unpaired result")
        row = dict(item, v41=old["v41"], together=old["together"], profile=ref["profile"])
        for arm in ARMS:
            check_signals(row[arm], row["profile"])
        for arm, k in (("v41","original"), ("together","final")):
            require([row[arm][f] for f in ("joint","completeness","applied","misuse")] == ref[k][:4],
                    "Original panel mismatch")
        rows.append(row)
    require(len({r["assignment"] for r in rows}) * 2 == n and
            len({(r["assignment"],r["profile"]) for r in rows}) == n, "Missing pair")
    return rows


def describe(rows):
    result = {}
    for a in ARMS:
        stats = {k: sum(r[a].get(k, 0) for r in rows) for k in FIELDS}
        stats["median_words"] = median(r[a]["length"] for r in rows)
        stats["full_lost"] = sum(r["v41"]["full"] and not r[a]["full"] for r in rows)
        stats["full_gained"] = sum(r[a]["full"] and not r["v41"]["full"] for r in rows)
        result[a] = stats
    return result


def report(data):
    rows = align(data)
    scores = describe(rows)
    split = {str(k): describe([r for r in rows if r["profile"] == k]) for k in (1,7)}
    paired_joint = {a: paired(rows, "action", a, "joint") for a in ARMS[:-1]}
    take = scores["action"]
    gate = (take["joint"] > scores["together"]["joint"] and take["joint"] > scores["trim"]["joint"]
            and take["full"] >= scores["together"]["full"] and take["misuse"] <= scores["together"]["misuse"]
            and split["1"]["action"]["joint"] > 0)
    if data["panel"] == "extension":
        gate = (gate and paired_joint["trim"]["ci_pp"][0] > 0 and
                paired_joint["together"]["ci_pp"][0] > 0 and take["full"] >= scores["v41"]["full"])
    return dict(panel=data["panel"], n=len(rows), totals=scores, profiles=split, versus=paired_joint,
                screen=gate, draws=DRAWS)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Statistics changed")
    print(stats["totals"], stats["screen"])
