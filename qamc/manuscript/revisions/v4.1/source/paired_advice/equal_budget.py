"""Score matched five-slot repeat and mixed-policy pools from an anonymous ledger."""

import argparse
from collections import Counter
from functools import lru_cache
from itertools import product
import json
from math import lcm
from pathlib import Path
from random import Random

N = 24
SEED = 47024
RESAMPLES = 10_000
ARMS = ('empty', 'compiled', 'full', 'compiled2', 'full2')
METRICS = ('B', 'S', 'P', 'S-B', 'P-S')
VIEWS = {'GLM': (0, 0), 'DeepSeek': (1, 1),
         'GLM_to_DeepSeek': (0, 1), 'DeepSeek_to_GLM': (1, 0)}
CONTRASTS = (('mix', 'repeat'), ('repeat', 'base'), ('mix', 'base'))
# Half credit, uniform ties over 1..5 unique texts, and the directional mean.
UNIT = 4 * lcm(*range(1, 6))


def _validate(q):
    if len(q['profiles']) != 2 or len(q['scores']) > 9:
        raise ValueError('Expected two profiles and at most nine texts')
    left, right = (p['delivery'] for p in q['profiles'])
    if set(left) != set(ARMS) or left.keys() != right.keys() or left['empty'] != right['empty']:
        raise ValueError('Expected the five registered arms with a common Empty index')
    ids = [v for p in (left, right) for v in p.values() if v is not None]
    if any(type(v) is not int for v in ids) or set(ids) != set(range(len(q['scores']))):
        raise ValueError('Delivery indices must cover exactly the observed texts')
    for text in q['scores']:
        if len(text) != 2 or any(len(g) != 2 for g in text):
            raise ValueError('Expected scores[text][grader][profile]')
        if any(x is not None and (type(x) is not int or x not in (0, 1, 2))
               for g in text for x in g):
            raise ValueError('Use first-line integer grades or null')
    return {k: (left[k], right[k]) for k in ARMS}, q['scores']


def _slots(d, anchor):
    other = 'full' if anchor == 'compiled' else 'compiled'
    base = (d['empty'][0],) + d[anchor]
    return {'base': base, 'repeat': base + d[anchor + '2'], 'mix': base + d[other + '2']}


def _pool(slots, scores):
    ids = sorted({t for t in slots if t is not None})
    if not ids:
        return {key: (0,) * len(METRICS) for key in (*VIEWS, 'mean')}
    # Index each text once. A failed slot must never receive weight in a tie.
    def score(j, t, p):
        return 0 if t is None else (scores[t][j][p] or 0) * (UNIT // 2)

    result = {}
    for view, (select, evaluate) in VIEWS.items():
        def best(profiles):
            values = [sum(score(select, t, p) for p in profiles) for t in ids]
            peak = max(values)
            tied = [t for t, v in zip(ids, values) if v == peak]
            return sum(score(evaluate, t, p) for t in tied for p in profiles) // len(tied)

        b = sum(score(evaluate, slots[0], p) for p in (0, 1))
        s = best((0, 1))
        p = best((0,)) + best((1,))
        result[view] = b, s, p, s - b, p - s
    result['mean'] = tuple((x + y) // 2 for x, y in zip(
        result['GLM_to_DeepSeek'], result['DeepSeek_to_GLM']))
    return result


def _bootstrap():
    rng = Random(SEED)
    draws = [rng.choices(range(N), k=N) for _ in range(RESAMPLES)]

    @lru_cache(maxsize=None)
    def interval(column):
        if len(set(column)) == 1:
            return [sum(column) / UNIT] * 2
        sample = sorted(sum(column[i] for i in draw) for draw in draws)
        return [sample[249] / UNIT, sample[9749] / UNIT]

    return interval


def _summary(points, interval):
    columns = dict(zip(METRICS, zip(*points)))
    totals = {k: sum(v) / UNIT for k, v in columns.items()}
    return dict(totals, intervals={k: interval(v) for k, v in columns.items()})


def _transitions(before, after, interval):
    def label(point):
        return 'separate' if point[-1] > 0 else 'shared'

    result = {}
    for a, b in product(('shared', 'separate'), repeat=2):
        flags = tuple(int(label(x) == a and label(y) == b) * UNIT for x, y in zip(before, after))
        result[a + '_to_' + b] = dict(n=sum(flags) // UNIT, interval=interval(flags),
                                       rows=[i for i, yes in enumerate(flags) if yes])
    return result


def _coverage(rows):
    cells = [pair for _, scores in rows for text in scores for pair in zip(*text)]
    return dict(questions=N, profile_assignments=2 * N, texts=len(cells) // 2,
                cells_per_judge=len(cells),
                missing=[sum(c[j] is None for c in cells) for j in (0, 1)],
                undelivered={k: sum(t is None for d, _ in rows for t in d[k]) for k in ARMS},
                repeated_text={k: sum(a is not None and a == b for d, _ in rows
                                      for a, b in zip(d[k], d[k + '2']))
                               for k in ('compiled', 'full')}, pools={})


def report(data):
    """Return totals and paired intervals for Compiled-first and Full-first pools."""
    if len(data) != N:
        raise ValueError('Expected all 24 questions')
    rows = [_validate(q) for q in data]
    interval = _bootstrap()
    coverage = _coverage(rows)
    out = dict(coverage=coverage, seed=SEED, resamples=RESAMPLES)
    for anchor in ('compiled', 'full'):
        panels = {name: [] for name in ('base', 'repeat', 'mix')}
        sizes = {name: [] for name in panels}
        for delivery, scores in rows:
            for name, slots in _slots(delivery, anchor).items():
                valid = [i for i in slots if i is not None]
                sizes[name].append((len(slots), len(valid), len(set(valid))))
                panels[name].append(_pool(slots, scores))
        coverage['pools'][anchor] = {}
        for name, triples in sizes.items():
            nominal, delivered, unique = zip(*triples)
            coverage['pools'][anchor][name] = dict(
                slots=sum(nominal), delivered=sum(delivered), texts=sum(unique),
                size_counts={str(k): v for k, v in sorted(Counter(unique).items())})
        out[anchor] = {}
        for view in (*VIEWS, 'mean'):
            pool = {name: [q[view] for q in panel] for name, panel in panels.items()}
            result = {name: _summary(values, interval) for name, values in pool.items()}
            for new, old in CONTRASTS:
                diffs = [tuple(x - y for x, y in zip(a, b)) for a, b in zip(pool[new], pool[old])]
                result[new + '_minus_' + old] = _summary(diffs, interval)
            if view in ('GLM', 'DeepSeek'):
                result['transitions'] = {
                    old + '_to_' + new: _transitions(pool[old], pool[new], interval)
                    for new, old in CONTRASTS}
            out[anchor][view] = result
    return out


def self_test():
    def case(e, c, f, c2, f2, grades):
        profiles = [dict(delivery=dict(empty=e, compiled=c[p], full=f[p],
                                       compiled2=c2[p], full2=f2[p])) for p in (0, 1)]
        return dict(profiles=profiles, scores=grades)

    z, l, r, both = [0, 0], [2, 0], [0, 2], [2, 2]
    dup = (0, 0)
    # Compiled's first pair is complementary. Only Full's second pair adds a shared optimum.
    shared = case(0, (1, 2), dup, (1, 2), (3, 3), [[v, v] for v in (z, l, r, both)])
    # The two new Full texts help different profiles. Both old texts fail.
    split = case(0, dup, dup, dup, (1, 2), [[v, v] for v in (z, l, r)])
    null = (None, None)
    failed = case(None, null, null, null, null, [])
    panel = [shared] * 8 + [split] * 8 + [failed] * 8
    out = report(panel)
    a = out['compiled']['GLM']
    assert a['mix_minus_repeat']['P'] == 16 and a['mix_minus_repeat']['S'] == 16
    assert a['mix_minus_repeat']['P-S'] == 0
    lo, hi = a['mix_minus_repeat']['intervals']['P-S']
    assert lo < 0 < hi
    assert out['full']['GLM']['mix_minus_repeat']['P'] == -16
    assert out['compiled']['mean']['mix'] == a['mix']
    assert a['repeat_minus_base']['intervals']['P'] == [0, 0]
    tr = a['transitions']['base_to_mix']
    assert tr['separate_to_shared']['rows'] == list(range(8))
    assert tr['shared_to_separate']['rows'] == list(range(8, 16))
    assert sum(v['n'] for v in tr.values()) == N
    assert out['coverage']['pools']['compiled']['mix']['slots'] == 120
    assert out['coverage']['pools']['compiled']['repeat']['texts'] == 32
    # A three-way tie counts distinct texts, including one with a missing evaluation.
    tied = [[[2, 0], [None, 0]], [[1, 1], both], [[0, 2], z]]
    scores = _pool((0, 1, 2, 1, 1), tied)
    assert scores == _pool((0, 2, 1), tied)
    assert scores['GLM_to_DeepSeek'][-1] == -2 * UNIT // 3
    assert scores['mean'][-1] == -UNIT // 3
    assert _pool((None, 0, 1, None, 0), [[[None, 0], both], [z, z]])['GLM_to_DeepSeek'][1] == UNIT
    print('Passed matched pools, mirrored estimates, paired intervals, transitions and tie checks.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--input', type=Path, help='Path to an anonymous ledger.json')
    mode.add_argument('--self-test', action='store_true')
    args = cli.parse_args()
    if args.self_test:
        if not __debug__:
            cli.error('Run --self-test without Python optimization')
        self_test()
    else:
        print(json.dumps(report(json.loads(args.input.read_bytes())), indent=2))
