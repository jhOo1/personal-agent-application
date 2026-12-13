"""Question-level certificates for choosing different answers on an observed pool."""
from itertools import permutations
from pathlib import Path
import argparse
import json
from random import Random

import limits


def margins(row, strict=False):
    deliveries, scores = limits._validate(row)
    low, high = limits._endpoints(scores, strict)
    # The last, zero-valued row supports failed deliveries and an empty pool.
    choices = range(len(low))
    top = [max(col) for col in zip(*low)]
    minimum = min(sum(max(0, target - ceiling) for target, ceiling in zip(top, y))
                  for y in high)
    common_low = max(map(sum, low))
    maximum = max([0] + [
        min(high[a][0] - low[b][0], high[b][1] - low[a][1],
            high[a][0] + high[b][1] - common_low)
        for a, b in permutations(choices, 2)])

    def delivery_bound(index, own, other):
        return min(sum(own[j][i] - other[y][i] for i, j in enumerate(index) if j != y)
                   for y in choices)

    bands = {'P-S': [minimum, maximum]}
    for arm, index in deliveries.items():
        if arm != 'empty':
            bands[arm] = [delivery_bound(index, low, high),
                          delivery_bound(index, high, low)]
    return bands


def report(data, verify=True):
    out = {}
    for scale in ('graded', 'strict'):
        v = [margins(q, scale == 'strict') for q in data]
        summary = {}
        for name in v[0]:
            intervals = [d[name] for d in v]
            assert all(lo <= hi for lo, hi in intervals)
            summary[name] = dict(
                positive=sum(lo > 0 for lo, _ in intervals),
                possible=sum(hi > 0 for _, hi in intervals),
                equal=sum(lo == hi == 0 for lo, hi in intervals),
                negative=sum(hi < 0 for _, hi in intervals),
                total=list(map(sum, zip(*intervals))))
        if verify:
            bounds = limits.report(data)[scale]
            assert summary['P-S']['total'] == bounds['common']['P-S']
            assert summary['P-S']['positive'] == bounds['common']['P>S'][0]
            for a, s in bounds['arms'].items():
                assert summary[a]['total'] == s['A-S']
                assert summary[a]['positive'] == s['A>S'][0]
                assert summary[a]['possible'] == s['A>S'][1]
                assert summary[a]['negative'] == s['A<S'][0]
        out[scale] = summary
    return out


def test():
    rng = Random(47024)
    rows = []
    for n in range(10):
        for _ in range(20):
            pick = lambda: rng.choice(list(range(n))+[None])
            shared = pick()
            other = list(range(n)) + [pick() for _ in range(10-n)]
            rng.shuffle(other)
            profiles = [dict(delivery=dict(empty=shared, **{str(k): x for k, x in
                              enumerate(other[i::2])})) for i in range(2)]
            rows.append(dict(profiles=profiles, scores=[[
                [rng.choice([0,1,2,None]) for _ in range(2)] for _ in range(2)] for _ in range(n)]))
    for row in rows:
        report([row])
    print('200 synthetic paired questions match extreme-cell witnesses on both scales.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('ratings', nargs='?', type=Path, default=Path(__file__).with_name('ratings.json'))
    ap.add_argument('--test', action='store_true')
    args = ap.parse_args()
    if args.test:
        test()
    else:
        print(json.dumps(report(json.loads(args.ratings.read_bytes())), indent=2))
