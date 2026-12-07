"""Recompute the published complete-case table using the anonymous source rows."""
import json
from collections import Counter
from pathlib import Path

from strata import summarize

here = Path(__file__).resolve().parent
def read(name):
    return json.loads((here / name).read_bytes())

rows = read("ANONYMOUS.json")
table = read("RESULTS.json")
assert summarize(rows) == read("STRATA.json")
common = [r for r in rows if all(v["match"] is not None and v["short"] is not None
                                 for v in r["scores"].values())]
assert len(rows) == table["assigned"] and len(common) == table["common"]
assert sum(r["positions"] for r in common) == table["positions"]

def value(row, method, field):
    scores = row["scores"][method]
    return scores["match"] if field == "match" else scores["short"][field]

for field, totals in table["totals"].items():
    for method, total in totals.items():
        assert sum(value(r, method, field) for r in common) == total
for other, recorded in table["paired"].items():
    differences = {}
    for field in ("match", "Judge"):
        diffs = [value(r, "qamc", field) - value(r, other, field) for r in common]
        differences[field] = diffs
        omitted = [sum(diffs) - x for x in diffs]
        assert recorded[field] == dict(higher=sum(x > 0 for x in diffs), tie=diffs.count(0),
                                       lower=sum(x < 0 for x in diffs), leave_one=[min(omitted), max(omitted)])
    assert recorded["opposite_order"] == sum(x*y < 0 for x,y in zip(*differences.values()))
print("All published score totals, paired contrasts, leave-one-group ranges and missing-score bounds verified.")

delivery_rows = read("DELIVERY_ROWS.json")
delivery = read("DELIVERY.json")
assert len(delivery_rows) == delivery["groups"]
ratings = Counter()
for row in delivery_rows:
    first, second = row["forward"], row["reverse"]
    category = "missing" if None in (first, second) else first if first == second else "disagree"
    assert row["delivery"] == category
    ratings[category] += 1
assert ratings == delivery["counts"]
print("Order-balanced task-only outcomes verified.")
