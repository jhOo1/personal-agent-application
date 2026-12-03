"""Locate supporting-pair errors with fixed, fully matched answers on both rubrics."""
from collections import Counter
import json
import sys

from shared_scope_full_panel import assigned_rows, joint_bounds

ARMS = ("fixed", "empty", "grounded", "rp", "memadapter")


def passed(row, arm):
    lo, hi = joint_bounds([row], arm)
    return bool(lo) if lo == hi else None


def main():
    rows = assigned_rows()
    pairs = [(a,b) for a in rows if a["stratum"] == "all_A"
             for b in rows if b["stratum"] == "B_only" and
             a["family"] == b["family"] and a["inputs"] != b["inputs"]]
    failure = Counter()
    repeats = Counter()
    recovery = Counter()
    errors = {}
    for a,b in pairs:
        left,right = passed(a,"protected"),passed(b,"protected")
        assert left is not None and right is not None
        failure["both_correct" if left and right else "ignore_only_failed" if right else
                "support_only_failed" if left else "both_failed"] += 1
        if left and not right:
            repeats[b["uid"]] += 1
            errors[b["uid"]] = b
            for arm in ARMS:
                if passed(b,arm):
                    recovery[arm] += 1
    distinct = {arm:sum(passed(b,arm) is True for b in errors.values()) for arm in ARMS}
    available = {u for u,b in errors.items() if any(passed(b,arm) for arm in ARMS)}
    unknown = {u for u,b in errors.items() if u not in available and any(passed(b,arm) is None for arm in ARMS)}
    report = {"pairs":len(pairs), "unique_ignore":len({a["uid"] for a,b in pairs}),
              "unique_support":len({b["uid"] for a,b in pairs}),"failure_side":failure,
              "only_support_failed_distinct":len(errors),"distinct_exact_recovery":distinct,
              "pair_exact_recovery_keep_ignore_fixed":{arm:recovery[arm] for arm in ARMS},
              "hindsight_distinct_with_available_recovery":len(available),
              "hindsight_pairs_with_available_recovery":sum(repeats[u] for u in available),
              "unknown_any_recovery_distinct":len(unknown)}
    assert failure["both_correct"] == 16 and len(pairs)==28
    if "--private" in sys.argv:
        for u,b in errors.items():
            print(u,b["protected"],[arm for arm in ARMS if passed(b,arm)],repeats[u])
    else:
        print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
