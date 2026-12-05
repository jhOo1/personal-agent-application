"""Score private crossed review forms while preserving all unresolved assignments."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import argparse
import json

RATING_FIELDS = {"verdict", "reason", "decisive_action"}


def outcomes(keep_home, empty_home, keep_away, empty_away):
    keep_shared = keep_home * keep_away
    empty_shared = empty_home * empty_away
    # A switch is necessary within this two-answer pool only if both histories
    # are individually served and neither answer serves both.
    both_covered = max(keep_home, empty_home) * max(keep_away, empty_away)
    either_shared = max(keep_shared, empty_shared)
    return {"both_histories_individually_covered": both_covered,
            "different_answers_required_within_pair": both_covered - either_shared,
            "home_pass_difference": keep_home - empty_home,
            "away_pass_difference": keep_away - empty_away,
            "home_minus_away_advantage": (keep_home - empty_home) - (keep_away - empty_away),
            "keep_only_home_empty_only_away": keep_home * (1-empty_home) * (1-keep_away) * empty_away,
            "empty_only_home_keep_only_away": empty_home * (1-keep_home) * keep_away * (1-empty_away),
            "keep_shared": keep_shared, "empty_shared": empty_shared,
            "shared_pass_difference": keep_shared - empty_shared,
            "keep_repairs_home_and_transfers": keep_shared * (1 - empty_home),
            "either_answer_shared": either_shared}


def read_form(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def score(original, returned, primary_arm="KEEP"):
    if original.resolve() == returned.resolve() or not returned.is_dir():
        raise ValueError("Use a separate directory for returned reviewer files")
    entries = json.loads((original / "coordinator_only.json").read_bytes())
    keys = {r["item"]: r for r in entries}
    if len(keys) != len(entries) or not keys:
        raise ValueError("Duplicate or empty allocation")
    cells = defaultdict(dict)
    counts = Counter()
    for form in range(1, 5):
        name = f"reviewer_{form}.jsonl"
        originals = read_form(original / name)
        assigned = {r["item"]:r for r in originals}
        expected = {k for k, row in keys.items() if row["form"] == form}
        if len(assigned) != len(originals) or set(assigned) != expected:
            raise ValueError("Original packet does not match its key")
        seen = set()
        for row in read_form(returned / name):
            item = row["item"]
            if item in seen or item not in assigned:
                raise ValueError("Duplicate or misplaced rating")
            seen.add(item)
            source = assigned[item]
            if set(row) != set(source) or any(row[k] != source[k] for k in row.keys()-RATING_FIELDS):
                raise ValueError("Changed reviewer input")
            verdict = row["verdict"]
            if verdict not in ("pass", "fail", "uncertain", ""):
                raise ValueError("Unrecognized verdict")
            if verdict and not all(isinstance(row[k], str) and row[k].strip() for k in ("reason", "decisive_action")):
                raise ValueError("Missing action or reason")
            assigned[item] = row
        for item, row in assigned.items():
            key = keys[item]
            cell = (key["arm"], key["original_uid"] == key["history_uid"])
            family = cells[key["family"]]
            if cell in family:
                raise ValueError("Duplicate family cell")
            verdict = row["verdict"]
            counts[verdict or "missing"] += 1
            family[cell] = {"pass": (1,), "fail": (0,)}.get(verdict, (0, 1))
    order = [(primary_arm, True), ("EMPTY", True), (primary_arm, False), ("EMPTY", False)]
    totals = defaultdict(lambda: [0, 0])
    for family in cells.values():
        if set(family) != set(order):
            raise ValueError("Incomplete crossing in original key")
        possible = [outcomes(*values) for values in product(*(family[k] for k in order))]
        for k in possible[0]:
            vals = [v[k] for v in possible]
            k = k.replace("keep_", primary_arm.lower() + "_")
            totals[k][0] += min(vals)
            totals[k][1] += max(vals)
    return dict(families=len(cells), allocated=len(entries), judgments=dict(counts), bounds=dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("returned", type=Path)
    parser.add_argument("--primary-arm", choices=("KEEP", "RP"), default="KEEP")
    args = parser.parse_args()
    print(json.dumps(score(args.original, args.returned, args.primary_arm), indent=2))
