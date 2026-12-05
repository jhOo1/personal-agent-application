"""Pair first-delivery policies with a fixed limit of two additional draft slots."""
from collections import Counter, defaultdict
import json

from freeze_reflection import inventory, run
from partial_letter_bounds import verdict


def replay():
    rows, _ = inventory()
    tasks = defaultdict(dict)
    for r in rows:
        key = (r["method"], r["draw"])
        assert key not in tasks[r["uid"]]
        tasks[r["uid"]][key] = r
    assert len(tasks) == 48 and all(len(pool) == 6 for pool in tasks.values())
    reports = {}
    chosen = defaultdict(dict)
    for name, order in {
        "single": [(run.GATE, 0)],
        "primary_repeats": [(run.GATE, i) for i in range(3)],
        "alternate_second": [(run.GATE, 0), (run.PAPER, 0), (run.GATE, 1)],
        "alternate_last": [(run.GATE, 0), (run.GATE, 1), (run.PAPER, 0)],
    }.items():
        counts = Counter()
        for uid, pool in tasks.items():
            for depth, key in enumerate(order, start=1):
                r = pool[key]
                counts["examined_slots"] += 1
                if r["answer"]:
                    chosen[name][uid] = (r["answer"], verdict(r, False))
                    counts["delivered_at_" + str(depth)] += 1
                    counts["joint_" + verdict(r, False)] += 1
                    counts["completeness_known"] += r["old_completeness"] is not None
                    counts["completeness_sum"] += r["old_completeness"] or 0
                    for a in r["attributes"]:
                        if not a["appropriate"]:
                            counts["misuse"] += a["follow"] == 1
                            counts["inappropriate_slots"] += 1
                            counts["missing_misuse"] += a["follow"] is None
                    break
            else:
                chosen[name][uid] = (None, "no_delivery")
                counts["no_delivery"] += 1
        assert sum(counts["joint_"+k] for k in ("1","0","?")) + counts["no_delivery"] == 48
        reports[name] = counts
    pairs = Counter()
    for uid, (answer, grade) in chosen["alternate_second"].items():
        other_answer, other_grade = chosen["alternate_last"][uid]
        if answer == other_answer:
            assert grade == other_grade
            pairs["same_delivery_or_both_absent"] += 1
        else:
            pairs[grade + "_to_" + other_grade] += 1
    reports["order_comparison"] = pairs
    return reports


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
