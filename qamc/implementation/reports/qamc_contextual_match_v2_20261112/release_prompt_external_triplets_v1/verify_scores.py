"""Recompute the three fixed-answer comparisons from anonymous numerical grades."""
from collections import Counter
import json
from pathlib import Path

here = Path(__file__).resolve().parent
def load(name):
    return json.loads((here / name).read_text())

if __name__ == "__main__":
    data = load("ANONYMOUS_SCORES.json")
    match = load("MATCH.json")
    short = load("SHORT.json")
    rows = data["rows"]
    assert len(rows) == match["tasks"] == short["tasks"]
    assert sum(r["positions"] for r in rows) == match["positions"]
    for arm, sums in match["match"].items():
        for j, target in enumerate(sums):
            scores = [r["match"][arm][j] for r in rows]
            assert all(type(s) is int and 0 <= s <= r["positions"] for r, s in zip(rows, scores))
            assert sum(scores) == target
            if arm in match["contrast"]:
                diff = [r["match"]["qamc"][j] - s for r, s in zip(rows, scores)]
                assert match["contrast"][arm][j] == dict(wins=sum(d > 0 for d in diff),
                    losses=sum(d < 0 for d in diff), ties=diff.count(0), minimum_leave_one=sum(diff)-max(diff))
    for field, result in short["totals"].items():
        assert len(rows) == result["common"]
        for arm, target in result["sums"].items():
            scores = [r["short"][arm][field] for r in rows]
            assert all(type(s) is int and 0 <= s <= 5 for s in scores)
            assert sum(scores) == target
            if arm in result["directions"]:
                diffs = [r["short"]["qamc"][field] - s for r, s in zip(rows, scores)]
                assert Counter("higher" if d > 0 else "lower" if d < 0 else "tie" for d in diffs) == result["directions"][arm]
    assert data["synthetic"] == short["synthetic"]
    print("16 exposed tasks, 94 positions. Detailed/Figure14:", match["match"])
    print("Release-prompt Judge totals:", short["totals"]["Judge"]["sums"])
