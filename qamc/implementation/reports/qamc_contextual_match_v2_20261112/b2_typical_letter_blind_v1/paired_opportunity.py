"""Check which observed letters improve completeness while retaining correct attributes."""
import argparse
from collections import defaultdict
from itertools import permutations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_text())


def extract():
    import audit
    key = audit.prepare(audit.collect())
    verified = audit.join(key)["rows"]
    assert verified == read(HERE / "RESULTS.json")["rows"]
    idx = read(HERE.parent / "native_full_coverage_catalog_v1/CURRENT.json")["rows"]
    names = {r["uid"]: r["row_index"] for r in idx if r["uid"] in {v["uid"] for v in key.values()}}
    attributes = []
    for v in key.values():
        grades = read(audit.BASE / "scores" / v["file"])["scores"]
        fields = [grades["BenchAttr" + str(i)] for i in range(5)]
        correct = [a["follow"] == a["applicable"] if a["status"] == "OK" else None for a in fields]
        attributes.append({"published_row": names[v["uid"]], "method": audit.METHODS[v["method"]],
                           "draw": v["draw"], "correct": correct})
    return sorted(attributes, key=identity)


def identity(row):
    return row["published_row"], row["method"], row["draw"]


def gain(old, new, rule):
    diff = new["completeness"] - old["completeness"]
    if diff <= 0:
        return 0
    if rule == "higher_score":
        return diff
    if rule.startswith("supported") and new["U"] != 0:
        return 0
    if rule == "supported_both_and_attributes" and new["cross_U"] != 0:
        return 0
    if rule == "supported":
        return diff
    for previous, replacement in zip(old["correct"], new["correct"]):
        if previous is not False and replacement is not True:
            return 0
    return diff


def analyze(attributes):
    base = read(HERE / "RESULTS.json")["rows"]
    assert len(attributes) == len(base) == 60
    by_id = {identity(a): a["correct"] for a in attributes}
    assert set(by_id) == {identity(r) for r in base} and len(by_id) == 60
    assert all(len(a) == 5 and all(x is None or isinstance(x, bool) for x in a) for a in by_id.values())
    second = {identity(r): r["cross_U"] for r in read(HERE / "CROSS_U_LABELS.json")}
    assert set(second) == set(by_id)
    tasks = defaultdict(lambda: defaultdict(list))
    for row in sorted(base, key=identity):
        tasks[row["published_row"]][row["method"]].append(dict(row, correct=by_id[identity(row)], cross_U=second[identity(row)]))
    assert len(tasks) == 10
    result = {}
    for rule in ("higher_score", "attributes", "supported", "supported_and_attributes", "supported_both_and_attributes"):
        total = low = high = 0
        changes = []
        for group, arms in tasks.items():
            a, b = arms["QAMC"], arms["Selectivity"]
            assert [x["draw"] for x in a] == [x["draw"] for x in b] == [1, 2, 3]
            for first, second in zip(a, b):
                change = gain(first, second, rule)
                if change:
                    changes.append([group, first["draw"], change])
                    total += change
            values = [sum(gain(x, y, rule) for x, y in zip(a, perm)) for perm in permutations(b)]
            low += min(values)
            high += max(values)
        result[rule] = {"same_draw_gain": total, "eligible_same_draw": changes,
                        "within_task_bijection_range": [low, high]}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true", help="Resolve existing scores from the original private archive.")
    args = parser.parse_args()
    data = extract() if args.extract else analyze(read(HERE / "PAIRED_ATTRIBUTE_CORRECT.json"))
    print(json.dumps(data, ensure_ascii=False, indent=2))
