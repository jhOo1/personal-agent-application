"""Evaluate form-level response tendencies on the actual masked allocation."""
from collections import Counter, defaultdict
from itertools import combinations, permutations
import json
from pathlib import Path
import sys

from score_cross_history import outcomes


def summarize(key):
    cells = defaultdict(dict)
    by_form = defaultdict(Counter)
    order = ["KEEP_home", "EMPTY_home", "KEEP_away", "EMPTY_away"]
    for row in key:
        cell = row["arm"] + ("_home" if row["original_uid"] == row["history_uid"] else "_away")
        family, form = row["family"], row["form"]
        assert cell not in cells[family]
        cells[family][cell] = form
        by_form[form][cell] += 1
    assert len(cells) == 24
    assert all(set(f) == set(order) and set(f.values()) == {1,2,3,4} for f in cells.values())
    extremes = {}
    for n in range(5):
        totals = []
        for passing in combinations(range(1,5), n):
            counts = Counter()
            for family in cells.values():
                counts.update(outcomes(*(int(family[c] in passing) for c in order)))
            totals.append(counts)
        extremes[n] = {c: [min(t[c] for t in totals),max(t[c] for t in totals)]
                       for c in ("home_pass_difference","keep_repairs_home_and_transfers",
                                 "shared_pass_difference","different_answers_required_within_pair")}
    patterns = Counter(tuple(f[c] for c in order) for f in cells.values())
    assert sum(patterns.values()) == 24
    return dict(families=len(cells), counts_per_condition_across_forms={
                    c: sorted(f[c] for f in by_form.values()) for c in order},
                distinct_role_orders=len(patterns), possible_role_orders=len(list(permutations(order))),
                form_only_sensitivity_by_number_passing=extremes)


if __name__ == "__main__":
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_bytes())), indent=2,sort_keys=True))
