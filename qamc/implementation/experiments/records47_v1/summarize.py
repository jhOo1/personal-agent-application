"""Anonymous results. Each question contributes once to the paired comparison."""
from math import comb
from pathlib import Path
import json
import sys


def paired(pairs):
    wins = sum(x > y for x, y in pairs)
    losses = sum(x < y for x, y in pairs)
    n = wins + losses
    p = min(1., 2 * sum(comb(n, i) for i in range(min(wins, losses)+1)) / (2**n))
    return dict(wins=wins, losses=losses, ties=len(pairs)-n, exact_p=p)


def analyze(data):
    assert len(data) == len({i for i, *_ in data}) == 47
    assert sum(n for _, n, *_ in data) == 283
    assert sum(t for _, _, t, _ in data) == 26
    out = {}
    for g, name in enumerate(('Qwen', 'GLM')):
        for i, n, same, grades in data:
            assert len(grades) == 2 and len(grades[g]) == 3
            assert all(x is None or (0 <= x[0] <= n and x[1] == int(x[0] == n)) for x in grades[g])
            assert grades[g][0] and grades[g][1]
            if same:
                assert grades[g][0] == grades[g][2]
        cells = [grades[g] for _, _, _, grades in data]
        pairs = [(c[1], y[1]) for c, _, y in cells if y]
        hits = [sum(m[0] for m in seq if m) for seq in zip(*cells)]
        exact = [sum(m[1] for m in seq if m) for seq in zip(*cells)]
        missing = [n for _, n, _, grades in data if grades[g][2] is None]
        assert hits[:2] == [[247,268],[250,273]][g] and exact[:2] == [[27,34],[29,41]][g]
        changed = [[sum(x[g][k][j] for _, _, same, x in data if not same and x[g][2])
                    for k in (0,2)] for j in (0,1)]
        bounds = [exact[0]-exact[2]-len(missing), exact[0]-exact[2]]
        matched = [sum(x[k][0] for x in cells if x[2]) for k in (0, 2)]
        out[name] = dict(hits=hits, exact=exact, matched_hits=matched, paired=paired(pairs), unknown=len(missing),
                         unknown_slots=sum(missing), net_bounds=bounds, changed=changed)
    return out


if __name__ == '__main__':
    f = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('grades.json')
    print(json.dumps(analyze(json.loads(f.read_bytes())), indent=2))
