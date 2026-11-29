"""Post-hoc upper bound for every switch table over the frozen observable signature."""
from collections import defaultdict
from itertools import product
from replay import HERE, PANEL, load, score, write


def audit():
    features = load(HERE / "FEATURES.json")
    rows = [r for r in load(PANEL)["rows"] if all(None not in score(r,c) for c in ("common","figure17"))]
    strata = "ABC"
    start = [0]*6
    common = [0]*6
    deltas = defaultdict(lambda:[0]*6)
    for r in rows:
        key = tuple(sorted(features[r["uid"]].items()))
        d = deltas[key]
        offset = strata.index(r["stratum"])*2
        for j,(a,b) in enumerate(zip(score(r,"figure17")[:2],score(r,"common")[:2])):
            start[offset+j] += a
            common[offset+j] += b
            d[offset+j] += b-a
    base = [sum(start[j::2]) for j in range(2)]
    counts = dict(tables=0, protect_B_C=0, protect_B_C_and_beat_figure17_both=0)
    frontier = {}
    for bits in product((0,1), repeat=len(deltas)):
        values = start.copy()
        for bit,delta in zip(bits,deltas.values()):
            if bit:
                values = [a+b for a,b in zip(values,delta)]
        counts["tables"] += 1
        if any(values[i]<common[i] for i in range(2,6)):
            continue
        counts["protect_B_C"] += 1
        a,b = [sum(values[j::2]) for j in range(2)]
        counts["protect_B_C_and_beat_figure17_both"] += a>base[0] and b>base[1]
        frontier[a] = max(frontier.get(a,-1),b)
    keep = []
    best = -1
    for a,b in sorted(frontier.items(),reverse=True):
        if b > best:
            keep.append([a,b])
            best = b
    return dict(common_tasks=len(rows),signatures=len(deltas),counts=counts,
                protected_overall_pareto=keep,threshold_B_C=common[2:],pure_figure17=base)


if __name__ == "__main__":
    import sys
    result = audit()
    if sys.argv[1:] == ["--write"]:
        write(HERE/"SIGNATURE_ORACLE.json",result)
    else:
        assert result == load(HERE/"SIGNATURE_ORACLE.json")
    print(result)
