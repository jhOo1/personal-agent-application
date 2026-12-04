"""Count indistinguishable group outcomes; export no task or group identifiers."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys


def patterns(grades):
    groups = defaultdict(list)
    for uid, label in grades["labels"].items():
        assert label in "ABC" and len(label) == 1
        pair = [grades["outcomes"][uid][a]["match"] for a in ("QAMC","RP")]
        assert all(v is None or type(v) is int and v in (0,1) for v in pair)
        code = label + "".join("?" if v is None else str(v) for v in pair)
        groups[grades["groups"][uid]].append(code)
    assert len(groups)==43 and sum(map(len,groups.values()))==88
    return dict(sorted(Counter(" ".join(sorted(codes)) for codes in groups.values()).items()))


if __name__ == "__main__":
    print(json.dumps(patterns(json.loads(Path(sys.argv[1]).read_bytes())),indent=2))
