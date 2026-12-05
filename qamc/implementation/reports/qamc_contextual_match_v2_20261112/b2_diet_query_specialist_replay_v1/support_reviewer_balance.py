"""Audit an already assigned four-reader development review without seeing any answers or returns."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

from score_cross_history import outcomes


def summarize(entries):
    cells = defaultdict(dict)
    order = (("RP", True), ("EMPTY", True), ("RP", False), ("EMPTY", False))
    assigned = {r: Counter() for r in range(1, 5)}
    tokens = set()
    for entry in entries:
        family, form = entry["family"], entry["form"]
        cell = (entry["arm"], entry["original_uid"] == entry["history_uid"])
        if cell not in order or cell in cells[family] or entry["item"] in tokens or form not in assigned:
            raise ValueError("Unexpected or duplicate assignment")
        tokens.add(entry["item"])
        cells[family][cell] = form
        assigned[form][cell] += 1
    if len(cells) != 14 or any(set(row) != set(order) or len(set(row.values())) != 4 for row in cells.values()):
        raise ValueError("Expected four distinct readers and four cells for each of 14 sources")
    # A deliberately extreme null: two raters pass everything, two fail everything.
    # This is a sensitivity illustration, not a model of actual reviewer behavior.
    ranges = defaultdict(list)
    for lenient in combinations(assigned, 2):
        totals = Counter()
        for row in cells.values():
            totals.update(outcomes(*(int(row[cell] in lenient) for cell in order)))
        for name, value in totals.items():
            ranges[name].append(value)
    return dict(source_groups=len(cells), assignments=len(tokens),
                columns=["RP_home", "EMPTY_home", "RP_other", "EMPTY_other"],
                per_form=[[assigned[r][cell] for cell in order] for r in assigned],
                two_lenient_two_strict={k: [min(v), max(v)] for k, v in ranges.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coordinator_key", type=Path)
    print(json.dumps(summarize(json.loads(parser.parse_args().coordinator_key.read_bytes())), indent=2))
