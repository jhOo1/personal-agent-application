"""Check all recovered aspect lists and compute fully paired outcomes."""
import argparse
import json
from pathlib import Path

from authority_results import baseline, ADVICE
from confirmation_results import TRACKS, require, passed
from support_results import load

LOCK = "296ed86028fbbe6d27419db25fd83024c6a0b7b72004ab2dce82e519c011d0dd"
ARMS = ("repeat", "linked", "verified", "empty")


def report(data):
    track, _, pb, earlier, _, positions = baseline()
    rp = {r["label"]: r for r in load("advice_retest")["rows"]}
    require(data["version"] == LOCK and len(data["status"]) == 69, "Unknown panel")
    expected = {l for l, v in data["status"].items() if v["current"]["salvaged"] and v["current"]["active"]}
    require(set(data["changes"]) == expected and len(expected) == 12, "Review drift")
    affected = [k for k in rp if "rp_" + k in expected]
    require(len(affected) == 8 and len({rp[l]["question"] for l in affected}) == 1, "Wrong cluster")
    group = [data["status"]["rp_" + k] for k in affected]
    require(all(x["previous"]["count"] == 0 and not x["previous"]["active"]
                and x["current"]["count"] == 7 for x in group), "Wrong reader transition")
    compared = dict(positions=sum(positions[l] for l in affected),
                    prior=sum(earlier[l]["Micro"] for l in affected),
                    retest=sum(rp[l]["scores"]["support"]["Micro"] for l in affected))
    totals = {}
    for arm in ARMS:
        table = {i: list(x) for i, x in pb.items()}
        scores = {k: r["scores"]["support"] for k, r in rp.items()}
        for l, r in data["changes"].items():
            require(set(r["scores"]) == set(ARMS) and r["counts"]["empty"] == 0, "Incomplete panel")
            value = r["scores"][arm]
            if not r["counts"][arm]:
                require(value == r["scores"]["empty"], "Identical writer inputs")
            if l.startswith("rp_"):
                k = l[3:]
                require(set(value) == set(ADVICE) and all(type(x) is int for x in value.values())
                        and 0 <= value["Micro"] <= positions[k] and value["Macro"] in (0, 1)
                        and all(value[j] in range(6) for j in ADVICE[2:]), "Bad advice score")
                scores[k] = value
            else:
                i, k = map(int, l.split("-"))
                require(type(value) is int, "Missing grade")
                table[i][k] = value
        def sum_fields(labels):
            return {f: sum(scores[k][f] for k in labels) for f in ADVICE}
        totals[arm] = dict(cluster=sum_fields(affected), advice=sum_fields(rp),
                           persist=[sum(passed(t, table[i]) for i in track if track[i] == t) for t in TRACKS],
                           retained=sum(data["changes"]["rp_" + k]["counts"][arm] for k in affected))
    return dict(cluster=compared, results=totals)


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
        require(json.loads(args.check.read_bytes()) == stats, "Changed values")
    print(stats)
