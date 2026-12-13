"""Contrast intended delivery with a swap and with each common draft.

This is a descriptive breakdown of the two recorded studies. No new
generations, user scores, or question selection enter the comparison.
"""
import json
from itertools import product
from collections import Counter
from pathlib import Path
import benefit

HERE = Path(__file__).resolve().parent


def differences(base, left, right):
    a = left[0] - right[0]
    b = right[1] - left[1]
    own = left[0] + right[1]
    swapped = right[0] + left[1]
    shared = max(map(sum, (base, left, right)))
    assert own - swapped == a + b
    assert own - shared == min(a, b, own - sum(base))
    return a, b, own - sum(base)


def classify(row, arm):
    reference, = row['slots']['empty']
    l, r = row['slots'][arm]
    scores = row['scores']

    def known(t):
        return t is not None and all(None not in s for s in scores[t])

    if not (known(l) and known(r)):
        return 'missing_pair'
    matched = all(scores[l][j][0]+scores[r][j][1] > scores[r][j][0]+scores[l][j][1]
                  for j in range(2))
    if not matched:
        return 'no_swap_win'
    if not known(reference):
        return 'swap_missing_base'
    contrasts = [differences(scores[reference][j], scores[l][j], scores[r][j]) for j in range(2)]
    if all(min(d) > 0 for d in contrasts):
        return 'beats_shared'
    if any(min(a,b)<0 for a,b,d in contrasts):
        return 'opposite_preference'
    if any(min(a,b)==0 for a,b,d in contrasts):
        if any(contrasts[0][i]==contrasts[1][i]==0 for i in (0,1)):
            return 'tie_same_person'
        return 'tie_other'
    return 'baseline'


def explain(panel, summary):
    out = {}
    for arm in ('compiled', 'full', 'prior', 'records'):
        z = Counter(classify(r, arm) for r in panel)
        v = summary['arms'][arm]['questions']
        assert z['beats_shared'] == v['beat_shared']
        assert sum(z.values()) - z['missing_pair'] - z['no_swap_win'] == v['beat_swap']
        out[arm] = dict(z)
    return out


def audit():
    for x in product(range(3), repeat=6):
        a,b,g = differences(x[:2], x[2:4], x[4:])
        assert min(a,b,g)<=0 or a+b>0
    first = benefit.original()['three_slots']
    import pools
    old = []
    for r in pools.read()[1]:
        deliveries = [p['delivery'] for p in r['profiles']]
        slots = {a: [p[a] for p in deliveries] for a in ('compiled','full','prior','records')}
        assert deliveries[0]['empty'] == deliveries[1]['empty']
        slots['empty'] = [deliveries[0]['empty']]
        old.append(dict(slots=slots,scores=r['scores']))
    new = json.loads((HERE/'paired_confirm/grades.json').read_bytes())
    results = [explain(old, first), explain(new, benefit.summarize(new))]
    for out, n, m in zip(results, (5,3), (3,5), strict=True):
        z = Counter(out['compiled'])
        assert z['beats_shared']==n
        assert z['tie_same_person'] == m and z['tie_other'] == 10-m
        assert z['opposite_preference'] + z['baseline'] == 1
        assert not z['swap_missing_base']
    for s, target in zip((first,benefit.summarize(new)), ((7,6,0),(4,8,2)), strict=True):
        assert tuple(s['arms'][k]['questions']['no_zero'] for k in ('compiled','full','repeat'))==target
    return results


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
