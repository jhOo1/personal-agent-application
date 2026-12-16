"""Paired outcomes for the locked recipient change. Read only the verified codes."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from random import Random

from recheck_pilot import ARMS, FIELDS, TOPICS, b, digest, roster


def interval(delta):
    # Resample whole product categories. Each has both roles and both preferences.
    rng = Random(20261216)
    grouped = [sum(delta[i, v, s] for v in (0, 1) for s in (0, 1)) for i in range(len(TOPICS))]
    draws = sorted(sum(rng.choices(grouped, k=len(grouped))) for _ in range(10_000))
    return [round(100 * draws[i] / len(delta), 4) for i in (249, 9749)]


def evaluate(data):
    if data["lock"] != "34f0b6075809efb45efc5811ba9af01b96586606fcfcaa5bdba9434d1ef7ff0a":
        raise ValueError("Pilot policy changed")
    if data["roster"] != "08820cecdf7bc039570fd47e416d84e2918a3c2f57c27cb488e0e141f5594af6":
        raise ValueError("Pilot inputs changed")
    rows = data["rows"]
    inputs = roster()
    if rows.keys() != inputs.keys():
        raise ValueError("Incomplete roster")
    scores = {a: {} for a in ARMS}
    invalid, reads, outcomes = Counter(), Counter(), Counter()
    for k, row in rows.items():
        gold = inputs[k][2]
        if any(row[name] != val for name, val in gold.items()):
            raise ValueError("Unmatched reference choice")
        idx = gold["topic"], gold["variant"], gold["side"]
        j = gold["other"]
        reads["invalid"] += row["invalid"]
        reads["exact_scope"] += row["kept"] == [1-j]
        reads["distinct_final_inputs"] += len(set(row["wires"].values()))
        for a in ARMS:
            codes = row["codes"][a]
            invalid[a] += set(codes) != set(FIELDS)
            correct = [codes.get(f) == gold["expected"][f] for f in FIELDS]
            scores[a][idx] = int(all(correct))
            outcomes[a, "reassigned"] += correct[j]
            outcomes[a, "personal"] += correct[1-j]
            outcomes[a, "colleague" if not gold["variant"] else "club"] += all(correct)

    totals = {}
    for a, values in scores.items():
        totals[a] = dict(invalid=invalid[a], joint=sum(values.values()),
                         both_profiles=sum(values[i, v, 0] * values[i, v, 1]
                                           for i in range(len(TOPICS)) for v in (0, 1)),
                         **{name: outcomes[a, name] for name in
                            ("personal", "reassigned", "club", "colleague")})
    paired = {}
    for a in ("direct", "drop", "retain"):
        delta = {idx: scores["local"][idx] - score for idx, score in scores[a].items()}
        paired[a] = dict(gains=sum(d > 0 for d in delta.values()),
                         losses=sum(d < 0 for d in delta.values()), net=sum(delta.values()),
                         pp=100*sum(delta.values())/len(delta), ci95=interval(delta))
    advance = (min(p["net"] for p in paired.values()) >= 2
               and totals["local"]["reassigned"] > totals["direct"]["reassigned"]
               and totals["local"]["personal"] >= max(totals[a]["personal"]
                                                       for a in ("direct", "retain")) - 1)
    return dict(ledger=digest(data), n=len(rows), reader=dict(reads), policies=totals,
                local_minus=paired, advance=advance)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    result = evaluate(json.loads(args.ledger.read_bytes()))
    if args.save:
        b.fill.save(args.save, result)
    print(json.dumps(result, indent=2))
