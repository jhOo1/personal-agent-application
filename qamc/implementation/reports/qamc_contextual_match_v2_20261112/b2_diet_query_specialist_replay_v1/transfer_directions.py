"""Compare both observed directions of answer reuse over the same enrolled pairs."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent


def compare():
    helpers = run_path(str(HERE/"all_pair_transfer.py"))
    forward = {}
    helpers["analyze"](forward)
    scores = {(r["task"], r["task_history"]): r for r in
              helpers["rows"]("QWEN_WRITER_CORRECTION.json")["rows"]}
    reverse = helpers["rows"]("ALL_PAIR_REVERSE.json")["pairs"]
    assert len(reverse) == len(forward) == 86
    seen = set()
    matrix = Counter()
    by_group = defaultdict(list)
    for r in reverse:
        k = (r["task"], r["ignore"], r["applicable"])
        assert k not in seen and k in forward
        seen.add(k)
        a, b = (scores[k[0], j] for j in k[1:])
        own = helpers["verdict"](a["scores"]["KEEP"], a["positions"])
        assert own == r["ignore_own"] and a["group"] == b["group"] == r["group"]
        if r["identity_verified"]:
            assert len(r["crossed"]) == 2
            crossed = helpers["verdict"](r["crossed"], b["positions"])
        else:
            assert r["crossed"] is None
            crossed = "unknown"
        states = (own, crossed)
        back = "fail" if "fail" in states else "unknown" if "unknown" in states else "pass"
        assert back == r["reverse_shared"]
        matrix[forward[k], back] += 1
        by_group[r["group"]].append((forward[k], back))

    def bounds(pairs):
        low = sum((f == "pass") - (b != "fail") for f, b in pairs)
        high = sum((f != "fail") - (b == "pass") for f, b in pairs)
        return [low, high]

    pairs = [p for values in by_group.values() for p in values]
    omit = [bounds([p for g, values in by_group.items() if g != group for p in values]) for group in by_group]
    return dict(pairs=len(pairs), source_groups=len(by_group),
                forward_reverse={f+"/"+b: n for (f,b),n in sorted(matrix.items())},
                reverse_totals=dict(Counter(b for _,b in pairs)),
                difference_bounds=bounds(pairs),
                omit_one_group_bounds=[min(v[0] for v in omit), max(v[1] for v in omit)])


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
