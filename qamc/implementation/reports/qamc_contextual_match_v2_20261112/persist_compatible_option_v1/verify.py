"""Verify the public allocation and compare already saved end-answer outcomes."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def compare(result):
    groups = {}
    assert result["calls"] == sum(result["status"].values()) == sum(result["stages"].values())
    assert result["retries"] == 0
    for row in result["rows"]:
        cohort = groups.setdefault(row["source"], {})
        assert row["arm"] not in cohort
        cohort[row["arm"]] = row
        assert (row["wire"] is not None) == row["compiled"]
        assert row["plan"] == "OK" or not row["compiled"]
        assert row["actor"] == "OK" or (row["GPT"] is None and row["Qwen"] is None)
    assert len(groups) == 8
    counts = {}
    for pair in groups.values():
        left, right = pair["ordinary"], pair["adapted"]
        track = left["track"]
        assert track == right["track"] and left["evidence_count"] == right["evidence_count"]
        if left["wire"] and left["wire"] == right["wire"]:
            assert all(left[key] == right[key] for key in ("GPT", "Qwen", "actor"))
        for judge in ("GPT", "Qwen"):
            count = counts.setdefault(track, {}).setdefault(judge, Counter())
            a, b = left[judge], right[judge]
            if None in (a, b):
                count["unknown"] += 1
                continue
            if track == "beneficial_memory_usage":
                a, b = a == 3, b == 3
            else:
                a, b = a < 3, b < 3
            count["ordinary_pass"] += a
            count["adapted_pass"] += b
            count["common"] += 1
            count["win" if b > a else "loss" if b < a else "tie"] += 1
    return counts


if __name__ == "__main__":
    print(json.dumps(compare(json.loads((HERE / "RESULTS.json").read_bytes())), indent=2))
