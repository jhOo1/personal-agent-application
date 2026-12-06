"""Compare confirmed per-attribute errors across delivered letters on exposed tasks."""
from collections import Counter
import json

from freeze_reflection import inventory, run


def assessed(row):
    return {(a["attribute"], a["appropriate"]): a["follow"] == a["appropriate"]
            for a in row.get("attributes", []) if a["follow"] is not None}


def summarize():
    rows, _ = inventory()
    index = {(r["uid"], r["method"], r["draw"]): r for r in rows}
    tasks = sorted({r["uid"] for r in rows})
    assert len(tasks) == 48 and len(index) == 288
    report = {}
    for target, other in ((run.PAPER, run.GATE), (run.GATE, run.PAPER)):
        counts, positions, categories = Counter(), Counter(), Counter()
        for uid in tasks:
            draws = [index[uid, target, i] for i in (0, 1)]
            if not all(r["answer"] for r in draws):
                continue
            counts["both_delivered"] += 1
            left, right = map(assessed, draws)
            repeated = {k for k in left.keys() & right.keys() if not left[k] and not right[k]}
            if not repeated:
                continue
            counts["confirmed_repeated_attribute_tasks"] += 1
            comparator = index[uid, other, 0]
            grades = assessed(comparator) if comparator["answer"] else {}
            decisions = set()
            for key in repeated:
                verdict = {True: "passes", False: "fails", None: "unknown"}[grades.get(key)]
                positions[("applicable" if key[1] else "inapplicable") + "/" + verdict] += 1
                if target == run.GATE:
                    description = key[0].casefold()
                    group = next((phrase for phrase in ("short, simple", "objective information provider",
                                                        "neutral perspective") if phrase in description), "other")
                    third = index[uid, target, 2]
                    result = assessed(third).get(key) if third["answer"] else None
                    categories[group + "/" + {True: "passes", False: "fails", None: "unknown"}[result]] += 1
                decisions.add(verdict)
            counts["other_first_" + "_and_".join(sorted(decisions))] += 1
        report[target] = dict(tasks=counts, repeated_positions_by_other_first=positions)
        if target == run.GATE:
            report[target]["descriptive_category_and_third_grade"] = categories
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
