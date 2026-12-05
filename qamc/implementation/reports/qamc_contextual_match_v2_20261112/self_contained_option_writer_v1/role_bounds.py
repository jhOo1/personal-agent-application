"""Identify role-specific changes compatible with archived task Match counts."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def replay(root):
    original = root / "feasible_fallback_writer_v1"
    modified = root / "self_contained_option_writer_v1"
    old = read(original / "private/SETTLED.json")
    new = read(modified / "private/SETTLED.json")
    rows = defaultdict(Counter)
    seen = set()
    for path in (modified / "DetailedJudge/visible").glob("*/record.json"):
        uid = read(path)["unit"]["root_id"]
        assert uid not in seen
        seen.add(uid)
        prompt = read(path.with_name("request.json"))["messages"][-1]["content"]
        labels, = re.findall(r"^【intent】：([ABC]+)\s*$", prompt, re.M)
        n = len(labels)
        for track in ("DetailedJudge", "Figure14Judge"):
            def matches(record, arm):
                grade = record["grades"][track][uid][arm]
                value = grade.get("match", grade)
                assert grade["status"] == "OK" and value["positions"] == n
                return value["matched"]
            before = matches(old, "GENERAL")
            after = matches(new, "CONSTRUCT")
            for group in ("A", "B", "C", "BC"):
                k = sum(label in group for label in labels)
                if k == 0:
                    continue
                # Place as many matches outside or inside the role as possible.
                lower = max(0, after - (n - k)) - min(before, k)
                upper = min(after, k) - max(0, before - (n - k))
                counts = rows[track + "_" + group]
                counts.update(tasks=1, positions=k, lower=lower, upper=upper,
                              guaranteed_gain=int(lower > 0), guaranteed_loss=int(upper < 0),
                              exact=int(lower == upper))
    assert seen == set(old["writers"]) == set(new["writers"])
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
