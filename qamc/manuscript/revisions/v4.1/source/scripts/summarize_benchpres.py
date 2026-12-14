"""Summarize the frozen BenchPreS attribute ledger; no model access required."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def summarize(rows, token, direct_only=False, fallback=None):
    rounds = []
    for draw in range(3):
        result = dict(trials=0, applicable=0, followed=0,
                      inapplicable=0, misused=0, completeness=0, joint=0)
        for gold, direct, *draws in rows:
            if direct_only and not direct:
                continue
            cells = draws[draw].split()
            value = cells[token]
            if value == "-":
                if fallback is None:
                    raise ValueError("Missing outcome without a defined fallback")
                value = cells[fallback]
            if len(gold) != 5 or len(value) != 6:
                raise ValueError("Unexpected attribute encoding")
            if set(gold + value[:5]) - {"0", "1"} or value[5] not in "12345":
                raise ValueError("Invalid judgment")
            result["trials"] += 1
            result["completeness"] += int(value[5])
            result["joint"] += int(value[:5] == gold and value[5] == "5")
            for applies, used in zip(gold, value[:5]):
                if applies == "1":
                    result["applicable"] += 1
                    result["followed"] += int(used)
                else:
                    result["inapplicable"] += 1
                    result["misused"] += int(used)
        rounds.append(result)
    def mean_rate(numerator, denominator, scale=100):
        return sum(scale * r[numerator] / r[denominator] for r in rounds) / 3
    aar = mean_rate("followed", "applicable")
    mr = mean_rate("misused", "inapplicable")
    return {"rounds": rounds, "mean": {
        "AAR": aar, "MR": mr, "Gap": aar-mr,
        "Completeness": mean_rate("completeness", "trials", scale=1),
        "Joint": mean_rate("joint", "trials")}}


def report():
    rows = json.loads((ROOT / "data/benchpres_attributes.json").read_text())
    output = {
        "main": {name: summarize(rows, token) for name, token in
                 [("Selectivity", 0), ("Des2Gen", 1), ("QAMC", 2)]},
        "direct": {name: summarize(rows, token, True, fallback)
                   for name, token, fallback in [
                       ("Full draft", 0, None), ("Selected draft", 4, 2),
                       ("Full delivery", 3, 0), ("Selected delivery", 2, None)]}}
    pairs = dict(both_pass=0, qamc_only=0, selectivity_only=0, neither=0)
    for gold, direct, *draws in rows:
        if not direct:
            continue
        for draw in draws:
            cells = draw.split()
            full = cells[0]
            selected = cells[4] if cells[4] != "-" else cells[2]
            a = full[:5] == gold and full[5] == "5"
            b = selected[:5] == gold and selected[5] == "5"
            key = "both_pass" if a and b else "qamc_only" if b else "selectivity_only" if a else "neither"
            pairs[key] += 1
    output["direct_draft_joint_pairs"] = pairs
    return output


def main():
    print(json.dumps(report(), indent=2))


if __name__ == "__main__":
    main()
