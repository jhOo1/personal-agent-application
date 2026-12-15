"""Recompute the matched writer study and question-level uncertainty from scores."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirmation_results import require, passed, TRACKS
from support_results import load
import unified_grading_results as grade
from commission_results import baseline

LOCK = "76feb8f6574326648f444174a5d6ffe2db3097dda7b604fe9bb48ead5d61cf28"
KEYS = "fbaefaf50320e9ddee72f470d332c958b39b3f915280f3a9771c609d987d93ef"
ARMS = ("repeat", "first", "priority")
NEW = (*ARMS, "blank", "v41")
SEED, DRAWS = 20261215, 10000


def check(row, arms, positions):
    counts, n = row["ranks"], row["compete"]
    require(type(n) is int and n >= 0 and n != 1 and type(row["invalid"]) is bool,
            "Unknown ranking state")
    require(all(sorted(x) == list("ABC") and type(v) is int and v > 0 for x, v in counts.items())
            and sum(counts.values()) == (0 if row["invalid"] else n), "Incomplete orders")
    s = row["scores"]
    require(set(s) == set(arms), "Missing arm")
    if not any(k.startswith("A") for k in counts):
        require(s["first"] == s["repeat"], "First changed an untouched answer")
    if not counts.get("BAC"):
        require(s["priority"] == s["first"], "Priority changed an untouched answer")
    if positions:
        for z in s.values():
            grade.validate(dict.fromkeys(grade.ARMS, z), positions)


def summary(rows):
    orders = Counter()
    for item in rows:
        orders.update(item["ranks"])
    return dict(n=len(rows), competing=sum(x["compete"] > 0 for x in rows),
                invalid=sum(x["invalid"] for x in rows), orders=dict(orders),
                first=sum(any(k.startswith("A") for k in x["ranks"]) for x in rows),
                second=sum("BAC" in x["ranks"] for x in rows))


def prior(rows):
    old = load("proposal")["rows"]
    require(set(old) == set(rows), "Missing original positions")
    tracks, _, ratings = baseline()
    records, _, _ = grade.recover()
    counts = {r["label"]: r["positions"] for r in records}
    scores = {arm: {k: list(v) for k, v in ratings.items()} for arm in ARMS}
    advice = []
    for label, item in rows.items():
        require(item["compete"] == old[label]["dropped"], "Different preference count")
        if label.startswith("rp_"):
            check(item, ARMS, counts[label[3:]])
            advice.append(item)
        else:
            check(item, ARMS, None)
            i, slot = map(int, label.split("-"))
            for a in ARMS:
                value = item["scores"][a]
                require(type(value) is int, "Missing rating")
                scores[a][i][slot] = value
    require(len(advice) == 6, "Wrong profile count")
    result = {}
    for a in ARMS:
        good = [i for i, v in scores[a].items() if passed(tracks[i], v)]
        panel = [sum(tracks[i] == t for i in good) for t in TRACKS]
        totals = {f: sum(x["scores"][a][f] for x in advice) for f in grade.FIELDS}
        result[a] = dict(panel=panel, advice=totals)
    change = [result["priority"]["advice"][f]-result["repeat"]["advice"][f]
              for f in ("Macro", "Micro")]
    clear = all(p >= max(prev, live) for p, prev, live in zip(
        result["priority"]["panel"], [199, 176, 93], result["repeat"]["panel"], strict=True))
    return dict(ranking=summary(list(rows.values())), scores=result,
                advance=clear and min(change) >= 0 and max(change) > 0)


def comparison(pairs, control):
    def delta(q, field):
        return sum(row["scores"]["priority"][field] - row["scores"][control][field] for row in q)
    out = {}
    for f in ("Micro", "Macro", "Judge", "UPB"):
        changes = [delta(q, f) for q in pairs]
        scale = (100/6 if f == "Micro" else 50 if f == "Macro" else .5) / len(pairs)
        rng = Random(SEED)
        sims = sorted(sum(rng.choices(changes, k=len(pairs))) for _ in range(DRAWS))
        out[f] = dict(delta=round(sum(changes)*scale, 4),
                      ci=[round(sims[i]*scale, 4) for i in (DRAWS//40, -DRAWS//40-1)],
                      positive=sum(x > 0 for x in changes), negative=sum(x < 0 for x in changes))
    return out


def joint(row, arm):
    return bool(row["scores"][arm]["Macro"] and row["other"][arm]["Macro"])


def common(rows):
    def gain(r, a, b):
        return joint(r, a) and not r["scores"][b]["Macro"]
    return dict(n=len(rows),
                shared={a: sum(joint(r, a) for r in rows) for a in ("blank", "priority")},
                gains=sum(gain(r, "priority", "blank") for r in rows),
                losses=sum(gain(r, "blank", "priority") for r in rows))


def paired(pairs):
    require(len(pairs) == 23 and all(len(pair) == 2 for pair in pairs), "Wrong question count")
    rows = [r for pair in pairs for r in pair]
    for r in rows:
        check(r, NEW, 3)
        require(set(r["other"]) == {"priority", "blank"} and type(r["active"]) is bool and
                type(r["priority_active"]) is bool and (r["active"] or not r["priority_active"]),
                "Unknown shared profile")
        for score in r["other"].values():
            grade.validate(dict.fromkeys(grade.ARMS, score), 3)
        if not r["priority_active"]:
            require(r["scores"]["blank"] == r["scores"]["priority"]
                    and r["other"]["blank"] == r["other"]["priority"], "Unmatched empty condition")
    totals = {a: {f: sum(r["scores"][a][f] for r in rows) for f in grade.FIELDS} for a in NEW}
    effects = {a: comparison(pairs, a) for a in NEW if a != "priority"}
    data = effects["repeat"]
    decision = (data["Micro"]["ci"][0] > 0 and data["Macro"]["delta"] >= 0 and
                effects["v41"]["Macro"]["delta"] >= 0 and
                data["Judge"]["delta"] <= 0 and data["UPB"]["delta"] <= 0)
    return dict(ranking=summary(rows), totals=totals, priority_vs=effects,
                compatibility=common(rows), retained=common([r for r in rows if r["priority_active"]]),
                active=sum(r["active"] for r in rows), second=effects["first"]["Micro"]["ci"][0] > 0,
                advance=decision, draws=DRAWS, seed=SEED)


def report(data):
    rows = data["rows"]
    digest = sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()
    require(data["version"] == LOCK and digest == KEYS, "Wrong questions or policy")
    old = prior({k: v for k, v in rows.items() if not k.startswith("q_")})
    new = paired([rows[k]["paired"] for k in sorted(rows) if k.startswith("q_")])
    return dict(development=old, questions=new, advance=old["advance"] and new["advance"])


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path, nargs="?", default=HERE / "tastes.json")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = report(json.loads(args.ledger.read_bytes()))
    text = json.dumps(result, indent=1) + "\n"
    if args.save:
        args.save.write_text(text, encoding="utf8", newline="\n")
    else:
        require(json.loads(text) == load("tastes_stats"), "Results changed")
    print(result["development"], result["questions"]["totals"], result["advance"])
