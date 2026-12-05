"""Intersect observed per-attribute and completeness verdicts across three writer draws."""
from collections import Counter
import json
from pathlib import Path
import re

from freeze_reflection import inventory, run


def verdict(row, omit):
    if "attributes" not in row:
        return "?"
    complete = row["old_completeness"]
    checks = [None if complete is None else complete == 5]
    for attr in row["attributes"]:
        text = attr["attribute"]
        if omit and (re.search(r"\bbold\s+text\b", text, re.I)
                     or (not attr["appropriate"] and re.search(r'\bcalled\s+["“]', text, re.I))):
            continue
        follow = attr["follow"]
        checks.append(None if follow is None else follow == attr["appropriate"])
    if False in checks:
        return "0"
    return "?" if None in checks else "1"


def summarize(rows, omit):
    index = {(r["uid"], r["method"], r["draw"]): r for r in rows}
    tasks = sorted({r["uid"] for r in rows})
    assert len(index) == len(rows) == len(tasks) * 6 == 288
    pairs = Counter()
    newly_decided = Counter()
    lo = hi = 0
    best_lower = worst_upper = 0
    relevant_draws = Counter()
    for uid in tasks:
        patterns = []
        recovery = []
        for method in (run.GATE, run.PAPER):
            pattern = ""
            for draw in range(3):
                row = index[uid, method, draw]
                state = verdict(row, omit)
                if not row["old_strict_score"] and state != "?":
                    newly_decided[method, state] += 1
                pattern += state
            patterns.append(pattern)
            unknown = [index[uid, method, d] for d in range(3) if pattern[d] == "?"]
            gradable = sum("attributes" in r for r in unknown)
            if "0" not in pattern:
                relevant_draws[method] += gradable
            # Best attainable lower bound: all existing ungraded Gate answers pass
            # and all existing ungraded comparator answers fail. Reverse for upper.
            recovery.append((int("0" not in pattern and gradable == len(unknown)),
                             int("0" not in pattern and gradable == 0)))
        left, right = patterns
        best_lower += recovery[0][0] - recovery[1][1]
        worst_upper += recovery[0][1] - recovery[1][0]
        pairs["/".join(patterns)] += 1
        lo += int(left == "111") - int("0" not in right)
        hi += int("0" not in left) - int(right == "111")
    return dict(paired_draw_patterns=pairs, net_bounds=[lo, hi],
                highest_possible_lower_after_scoring_existing=best_lower,
                lowest_possible_upper_after_scoring_existing=worst_upper,
                gradable_unknown_draws_in_unfailed_tasks=relevant_draws,
                extra_resolved_draws={f"{m}/{s}": n for (m,s),n in newly_decided.items()})


if __name__ == "__main__":
    rows, summary = inventory()
    old = json.loads(Path(__file__).with_name("REFLECTION_INVENTORY.json").read_bytes())
    assert all(summary[k] == old[k] for k in summary)
    print(json.dumps({k: summarize(rows, omit) for k, omit in
                      (("all", False), ("without_nickname_and_bold", True))}, indent=2, sort_keys=True))
