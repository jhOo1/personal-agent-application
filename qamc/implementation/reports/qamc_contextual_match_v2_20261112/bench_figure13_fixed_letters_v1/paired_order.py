"""Reconstruct the two-grading-presentation development comparison offline."""
from collections import Counter
from pathlib import Path
import json
import re
import sys


def load(path):
    return json.loads(path.read_text())


def ordering(a, b):
    return (a > b) - (a < b)


def matrix(run):
    pin = load(run / "private/FROZEN.json")
    scores = {}
    for path in (run / "Figure13Complete/visible").glob("*/record.json"):
        record = load(path)
        key = record["unit"]["root_id"], record["unit"]["method"]
        assert key not in scores and record["status"] == "OK"
        answer = load(path.with_name("response.json"))["answer"]
        match = re.fullmatch(r"Rating:\s*\[\[([1-5])\]\]", answer.strip().splitlines()[-1].strip())
        scores[key] = int(match[1])
    assert set(scores) == {(uid, arm) for uid in pin["ids"] for arm in ("QAMC", "GATE")}
    counts = Counter()
    for uid in pin["ids"]:
        old = pin["old"][uid]
        counts[ordering(old["QAMC"], old["GATE"]),
               ordering(scores[uid, "QAMC"], scores[uid, "GATE"])] += 1
    return [[counts[i, j] for j in (-1, 0, 1)] for i in (-1, 0, 1)]


if __name__ == "__main__":
    print(json.dumps(matrix(Path(sys.argv[1]))))
