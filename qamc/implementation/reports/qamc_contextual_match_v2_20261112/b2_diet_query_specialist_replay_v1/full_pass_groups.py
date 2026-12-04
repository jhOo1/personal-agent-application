"""Source-level sensitivity of the fixed-writer full-pass comparison in the abstract."""
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path


def full_pass(scores, positions):
    if len(scores) != 2 or any(s is not None and not 0 <= s <= positions for s in scores):
        raise ValueError("Invalid dual-track Match")
    if any(s is not None and s < positions for s in scores):
        return 0, 0
    return int(None not in scores), 1


def analyze(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["intervened"]:
            keep = full_pass(row["scores"]["KEEP"], row["positions"])
            empty = full_pass(row["scores"]["EMPTY"], row["positions"])
            groups[row["group"]].append((keep[0]-empty[1], keep[1]-empty[0]))
    totals = [[sum(col) for col in zip(*group)] for group in groups.values()]
    lo, hi = map(sum, zip(*totals))
    patterns = Counter("positive" if l>0 else "negative" if h<0 else "tie" if l==h==0 else "unresolved"
                       for l,h in totals)
    means = [sum(Fraction(s[i],len(g)) for g,s in zip(groups.values(),totals))/len(groups) for i in range(2)]
    return dict(tasks=sum(map(len,groups.values())),groups=len(groups),group_directions=dict(patterns),
                total_net_bounds=[lo,hi],minimum_net_after_one_group_removed=min(lo-l for l,h in totals),
                equal_group_rate_bounds=list(map(str,means)))


if __name__=="__main__":
    rows=json.loads(Path(__file__).with_name("QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
    print(json.dumps(analyze(rows),indent=2,sort_keys=True))
