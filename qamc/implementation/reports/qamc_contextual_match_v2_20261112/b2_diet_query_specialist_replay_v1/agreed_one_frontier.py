"""Exact achievable pairs of net Match gains on two grading presentations."""
import json
import sys
from collections import defaultdict
from pathlib import Path


def frontier(changes):
    points = {(0, 0)}
    for dx, dy in changes:
        candidates = points | {(x + dx, y + dy) for x, y in points}
        best_y = None
        points = set()
        for x, y in sorted(candidates, reverse=True):
            if best_y is None or y > best_y:
                points.add((x, y))
                best_y = y
    return sorted(points)


def evaluate(root):
    def read(p):
        return json.loads((root/p).read_bytes())
    cards = read("b2_direct_packet_v1/private/FROZEN.json")["cards"]
    trial = read("qamc_agreed_one_support_v1/private/SETTLED.json")
    rows = []
    for uid in trial["writers"]:
        deltas = []
        for track in ("DetailedJudge", "Figure14Judge"):
            arm = trial["grades"][track][uid]
            assert all(arm[a]["status"] == "OK" for a in ("EMPTY", "LOCAL"))
            def matches(a):
                g = arm[a]
                return (g["match"] if track=="DetailedJudge" else g)["matched"]
            deltas.append(matches("LOCAL") - matches("EMPTY"))
        rows.append((cards[uid]["group"], cards[uid]["stratum"], *deltas))
    assert len(rows) == 47
    report = {}
    for name in ["all", "B_only", "all_A", "contains_C"]:
        selected = [r for r in rows if name=="all" or r[1]==name]
        groups = defaultdict(lambda: [0, 0])
        for group, _, x, y in selected:
            groups[group][0] += x
            groups[group][1] += y
        report[name] = dict(tasks=len(selected), groups=len(groups),
                            both_strictly_better=sum(x>0 and y>0 for _,_,x,y in selected),
                            task_frontier=frontier((x,y) for _,_,x,y in selected),
                            group_frontier=frontier(groups.values()))
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
