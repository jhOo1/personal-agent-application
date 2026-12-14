"""Report the format fallback against the unchanged strict reader ledger."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from confirmation_results import require
import referent_results as strict
from support_results import load

LOCK = "edef2e8820418394fa37e2e00d498f4ac907aba0cc8eca4ef0731df58d08bb73"


def rebuild(delta):
    base = load("referent")
    require(delta["version"] == LOCK and len(delta["changes"]) == 87, "Changed intervention")
    counts = Counter()
    for label, row in delta["changes"].items():
        old = base["rows"][label]
        strict.validate_row(row)
        require(old["n"] == row["n"] and old["choices"] != row["choices"], "Changed cohort")
        for arm in ("direct", "resolve"):
            if old["choices"][arm] != row["choices"][arm]:
                require(old["choices"][arm] is None and row["choices"][arm],
                        "A valid decision was replaced")
                counts[arm] += 1
        for arm, score in old["scores"].items():
            if arm not in old["choices"] or row["choices"][arm] == old["choices"][arm]:
                require(score == row["scores"][arm], "Existing answer rescored")
        base["rows"][label] = row
    require(counts == {"direct": 83, "resolve": 7}, "Different masks")
    return base


def report(delta):
    return strict.report(rebuild(delta))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("ledger", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--check", type=Path)
    args = p.parse_args()
    stats = report(json.loads(args.ledger.read_bytes()))
    if args.save:
        args.save.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    if args.check:
        require(json.loads(args.check.read_bytes()) == stats, "Changed statistics")
    print(stats["results"], stats["screen"])
