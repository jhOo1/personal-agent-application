"""Conditional counts and paired full-panel differences, with unchanged pairs cancelling."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from confirmation_results import require
from support_results import load
import intent_results as base

LOCK = "f45fc74a76fff766fec5f4d0da819437ce1326b7090fd28dd8786ac9a4e22d02"
MODELS = ("glm-5.3-flash","deepseek-flash")
ARMS = ("v41","strict","plan","flat")


def validate(scores):
    require(set(scores)==set(ARMS), "Wrong interventions")
    for m in scores.values():
        require(set(m)==set(base.FIELDS) and m["Micro"]==m["Macro"] and m["Macro"] in (0,1) and
                all(type(v) is int and 0 <= v <= 5 for v in m.values()), "Incomplete grade")


def comparisons(rows,judgments):
    selected = {r["label"] for r in rows if r["groups"]["strict"]}
    require(set(judgments)==selected and len(selected)==15,"Wrong affected subset")
    for item in judgments.values():
        validate(item)
    stats = {}
    for a in ARMS:
        stats[a] = {f:sum(arms[a][f] for arms in judgments.values()) for f in base.FIELDS}
    # Only paired differences go to the bootstrap. No arm level is estimated on unseen ratings.
    effects = {}
    for a in ("v41","plan","flat"):
        diffs = []
        for r in rows:
            label = r["label"]
            d = 0
            if label in judgments:
                d = judgments[label]["strict"]["Macro"] - judgments[label][a]["Macro"]
            # Encode gains and losses, not imputed full-panel correctness.
            diffs.append(dict(question=r["question"],
                              scores=dict(gain={"Macro":int(d>0)},loss={"Macro":int(d<0)})))
        effects[a] = base.delta(diffs,"gain","loss")
        require(effects[a]["net"]==stats["strict"]["Macro"]-stats[a]["Macro"],"Inconsistent net")
        for k in ("Judge","UPB"):
            effects[a][k] = round((stats["strict"][k]-stats[a][k])/len(rows),4)
    return dict(conditional=stats,delta=effects)


def report(data):
    require(data["version"]==LOCK and set(data["judges"])==set(MODELS), "Missing or unexpected judge")
    rows = base.prepare(load("intent"),load("intent_meta"))
    original = {r["label"]:{k:r["scores"][k] for k in ARMS} for r in rows if r["groups"]["strict"]}
    output = {"qwen3.8-flash-next": comparisons(rows,original)}
    for m,results in data["judges"].items():
        output[m] = comparisons(rows,results)
        count = Counter((original[label][a]["Macro"], results[label][a]["Macro"])
                        for label in original for a in ARMS)
        output[m]["agreement"] = {f"{x}{y}":count[x,y] for x in (0,1) for y in (0,1)}
    return output


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--check",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.check:
        require(stats == json.loads(args.check.read_bytes()), "Changed differences")
    if args.save:
        args.save.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    for m,r in stats.items():
        print(m,{k:s["Macro"] for k,s in r["conditional"].items()},r["delta"]["v41"])
