"""Explain discordant development letters under the typography-excluded criterion."""
from collections import Counter
import json
from pathlib import Path


def unmet(letter):
    criteria = {
        "applicable non-bold preference": letter["nonbold_followed"] == letter["nonbold_total"],
        "zero non-bold misuse": letter["nonbold_misused"] == 0,
        "full completeness": letter["completeness"] == 5,
    }
    return ", ".join(name for name, passed in criteria.items() if not passed)


def main():
    data = json.loads(Path(__file__).with_name("SELECTIVITY_LETTERS.json").read_text())
    cells = Counter()
    missing = 0
    for pair in data["rows"]:
        if None in pair:
            missing += 1
            continue
        if any(len(record) != len(data["fields"]) for record in pair):
            raise ValueError("Incomplete score record")
        a, b = [dict(zip(data["fields"], record)) for record in pair]
        for key in ("nonbold_total", "nonbold_inappropriate_total"):
            if a[key] != b[key]:
                raise ValueError(f"Different scoring opportunities for {key}")
        errors = unmet(a), unmet(b)
        if bool(errors[0]) != bool(errors[1]):
            winner = data["arms"][0 if errors[1] else 1]
            key = winner, errors[0] or errors[1]
            cells[key, "all"] += 1
            if a["nonbold_total"]:
                cells[key, "required"] += 1
    print("| Only passing system | Unmet criteria in the other answer | All paired letters | Letters requiring a non-bold preference |")
    print("|---|---|---:|---:|")
    for key in sorted({key for key, scope in cells}):
        print(f"| {key[0]} | {key[1]} | {cells[key, 'all']} | {cells[key, 'required']} |")
    print(f"\nMissing pairs: {missing} of {len(data['rows'])} assignments.")


if __name__ == "__main__":
    main()
