"""Sharp marginal bounds given only per-task role counts and total matches."""
import json
from pathlib import Path


def bounds(rows, indexes, track):
    positions = low = high = 0
    for row in rows:
        size = sum(row[:3])
        count = sum(row[i] for i in indexes)
        candidate, specialist = row[3 + track], row[5 + track]
        assert 0 <= min(candidate, specialist) <= max(candidate, specialist) <= size
        # A system can put at most size-count of its matches outside this group.
        low += max(0, candidate - (size - count)) - min(count, specialist)
        high += min(count, candidate) - max(0, specialist - (size - count))
        positions += count
    return [positions, low, high]


def summary(rows):
    assert len(rows) == 150 and sum(sum(r[:3]) for r in rows) == 818
    result = {}
    for subset, data in (("all", rows), ("contains_drive", [r for r in rows if r[2]])):
        result[subset] = {}
        for t, name in enumerate(("detailed", "figure14")):
            result[subset][name] = {label: bounds(data, indexes, t) for label, indexes in
                                    (("A", [0]), ("B", [1]), ("C", [2]), ("BC", [1, 2]), ("ABC", [0, 1, 2]))}
    return result


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("ADVICE_ROLE_ROWS.json").read_bytes())
    print(json.dumps(summary(rows), indent=2))
