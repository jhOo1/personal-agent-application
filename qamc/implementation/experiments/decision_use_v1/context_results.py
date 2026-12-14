"""Offline routing from the evidence masks to pre-existing writer outcomes."""
from argparse import ArgumentParser
from pathlib import Path
import json

from authority_results import baseline, ADVICE
from confirmation_results import require, passed, TRACKS
from support_results import load
import frontier_results
import mandate_results

LOCK = "3cb7e8fb686200721504383387f2c3328944fffbb803581aba4fc94306cb342e"
TESTS = ("rank", "anywhere", "personal", "independent")


def validate(data, keys):
    require(set(data) == set(keys), "Missing case")
    for rule in data.values():
        require(set(rule) == set(TESTS[1:]) and all(type(v) is bool for v in rule.values())
                and rule["independent"] <= rule["personal"] <= rule["anywhere"],
                "Inconsistent source masks")


def comparison(scores, original):
    result = {k: sum(item[k] for item in scores.values()) for k in ADVICE}
    changes = [s["Macro"] - original[l]["Macro"] for l,s in scores.items()]
    return dict(scores=result, gains=changes.count(1), losses=changes.count(-1))


def original(data):
    grid = load("soft")["changes"]
    mandates = load("mandate")
    by_case = mandate_results.check(mandates, grid)
    validate(data, grid)
    track, _, old, _, _, _ = baseline()
    results = []
    for repeat in range(2):
        panels, hits, advice = {}, {}, {}
        for rule in TESTS:
            pb = {i: list(v) for i,v in old.items()}
            rp = {r["label"]:r["scores"]["support"] for r in load("advice_retest")["rows"]}
            changed = []
            for label, features in data.items():
                flag = mandates["groups"][by_case[label]]["labels"]["rank"][repeat]
                override = not flag and features.get(rule, False)
                if override:
                    changed.append(label)
                x = grid[label]["scores"]["repeat" if flag or override else "none"]
                if label.startswith("rp_"):
                    rp[label[3:]] = x
                else:
                    i,k = map(int,label.split("-"))
                    pb[i][k] = x
            hits[rule] = {i:int(passed(t,pb[i])) for i,t in track.items()}
            advice[rule] = rp
            deltas = {t:[hits[rule][i]-hits["rank"][i] for i in track if track[i] == t] for t in TRACKS}
            panels[rule] = dict(changed=len(changed), changed_advice=sum(k.startswith("rp_") for k in changed),
                                persist=[sum(hits[rule][i] for i in track if track[i] == t) for t in TRACKS],
                                gains_losses=[[deltas[t].count(1),deltas[t].count(-1)] for t in TRACKS],
                                advice=comparison(rp,advice["rank"]))
        ref = load("mandate_stats")["results"]["rank"][repeat]
        require(panels["rank"]["persist"] == ref["persist"] and
                panels["rank"]["advice"]["scores"] == ref["advice"], "Reference drift")
        results.append(panels)
    return results


def additional(data):
    rows = frontier_results.validate(load("frontier"))
    validate(data, [r["label"] for r in rows if r["dense"]])
    original = {r["label"]: r["scores"]["rank"] for r in rows}
    results = {}
    for rule in TESTS:
        chosen, changed = {}, []
        for r in rows:
            l = r["label"]
            override = data.get(l,{}).get(rule,False) and not r["labels"].get("rank",True)
            if override:
                changed.append(r["question"])
            chosen[l] = r["scores"]["support" if override else "rank"]
        results[rule] = dict(changed=len(changed), questions_changed=len(set(changed)),
                             advice=comparison(chosen, original))
    return results


def report(data):
    require(data["version"] == LOCK, "Changed route")
    return dict(original=original(data["original"]),additional=additional(data["additional"]))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--check",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2)+"\n",encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Different result")
    print(stats["original"][0]["independent"],stats["additional"]["independent"])
