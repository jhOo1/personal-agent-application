"""Aggregate frozen RealPref outcome intervals without any network requests."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path


ARMS = ("QAMC", "REMINDER", "REMINDER-TARGET")
FIELDS = ("awareness", "compliance", "helpfulness", "joint")


def measure(row, arm, field):
    grades = row["grades"][arm]
    if field != "joint":
        return grades[field]
    compliance, helpfulness = grades["compliance"], grades["helpfulness"]
    if any(value is not None and value < 4 for value in (compliance, helpfulness)):
        return 0
    if compliance is None or helpfulness is None:
        return None
    return 1


def paired(rows, left, right, field):
    low, high = (0, 1) if field == "joint" else (1, 5)
    observed = []
    interval = [0, 0]
    for row in rows:
        a, b = (measure(row, arm, field) for arm in (left, right))
        if a is not None and b is not None:
            observed.append((a, b))
        interval[0] += (low if a is None else a) - (high if b is None else b)
        interval[1] += (high if a is None else a) - (low if b is None else b)
    differences = [a - b for a, b in observed]
    return {"pairs": len(observed), "sums": [sum(a for a, _ in observed), sum(b for _, b in observed)],
            "net": sum(differences), "win_tie_loss": [sum(d > 0 for d in differences), differences.count(0),
                                                       sum(d < 0 for d in differences)],
            "assigned_net_bounds": interval}


def settle(data):
    assigned, rows = data["assigned"], data["rows"]
    result = {"allocated": assigned, "scorer_qualification": data["qualification"], "ledger": data["ledger"]}
    if not data["qualification"]["passed"]:
        if rows:
            raise ValueError("The assessment ran without passing scorer qualification")
        return {**result, "status": "SCORER_QUALIFICATION_FAILED"}
    if len(rows) != assigned:
        raise ValueError("Allocated cases are missing from the ledger")
    compared = {f"{left}_vs_{right}": {field: paired(rows, left, right, field) for field in FIELDS}
                for left, right in zip(ARMS, ARMS[1:])}
    primary, withdrawal = compared.values()
    comp, help, joint = (primary[field] for field in ("compliance", "helpfulness", "joint"))
    passed = (joint["net"] >= 2 and joint["assigned_net_bounds"][0] > 0
              and bool(comp["pairs"]) and 4 * comp["net"] >= comp["pairs"]
              and bool(help["pairs"]) and 8 * help["net"] >= -help["pairs"])
    return {**result, "status": "SETTLED", "comparisons": compared,
            "competitive_gate": passed, "withdrawal_gate": withdrawal["joint"]["assigned_net_bounds"][0] > 0,
            "generation": {arm: dict(Counter(r["status"][arm] for r in rows)) for arm in ARMS},
            "qamc_stage_sequences": dict(Counter("/".join(r["stages"]) for r in rows))}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    args = p.parse_args()
    data = json.loads((args.run / "SETTLED.json").read_bytes())
    print(json.dumps(settle(data), indent=2, sort_keys=True))
