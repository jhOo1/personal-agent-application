"""Recompute paired pass margins with incomplete grading retained."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATES = ("fail", "unknown", "pass")


def replay(report):
    summary = {}
    for category, track in report["tracks"].items():
        counts = Counter()
        left, right = Counter(), Counter()
        for pair, n in track["paired_qwen"].items():
            a, b = pair.split("/")
            assert a in STATES and b in STATES and type(n) is int and n > 0
            left[a] += n
            right[b] += n
            known = "unknown" not in (a, b)
            counts.update(
                assigned=n,
                common=known * n,
                wins=(known and a == "pass" and b == "fail") * n,
                losses=(known and a == "fail" and b == "pass") * n,
                ties=(known and a == b) * n,
                lower=((a == "pass") - (b != "fail")) * n,
                upper=((a != "fail") - (b == "pass")) * n,
            )
        assert track["qamc"] == left and track["structured_qwen"] == right
        assert sum(track["structured_kimi"].values()) == counts["assigned"]
        assert counts["wins"] + counts["losses"] + counts["ties"] == counts["common"]
        summary[category] = dict(counts)
    return summary


if __name__ == "__main__":
    print(json.dumps(replay(json.loads((HERE / "RESULT.json").read_bytes())), indent=2, sort_keys=True))
