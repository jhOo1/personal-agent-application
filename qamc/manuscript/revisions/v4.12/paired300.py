"""Recompute paired counts and repeated-question sensitivity for Table 20.

Each row gives [question group, release index within split, mixed, Q errors,
D errors]. Null means unindexed. Remaining entries are [Q errors, D errors]
for explicit pairs and [Q errors, null] for the implicit anonymous margin.
No matching to guessed IDs. Only Python's standard library is needed.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import permutations
import json
from math import comb
from pathlib import Path


def net(a, d, m):
    return int(a == 0) - int(d == 0)


METRICS = dict(
    wins=lambda a, d, m: int(a == 0 < d),
    losses=lambda a, d, m: int(d == 0 < a),
    onewins=lambda a, d, m: int(a == 0 and d == 1),
    oneloss=lambda a, d, m: int(d == 0 and a == 1),
    manywins=lambda a, d, m: int(a == 0 and d >= 2),
    manyloss=lambda a, d, m: int(d == 0 and a >= 2),
    manynet=lambda a, d, m: int(a == 0 and d >= 2) - int(d == 0 and a >= 2),
    net=net,
    mixednet=lambda a, d, m: m * net(a, d, m),
    mixedwins=lambda a, d, m: m * int(a == 0 < d),
    mixedloss=lambda a, d, m: m * int(d == 0 < a),
)


def residual(block, free, score):
    """Extrema for one history type and width. A score uses only 0, 1, 2+ errors."""
    left = block['remaining']
    assert len(free) == len(left)
    if block['split'] == 'exp':
        # The pair stays together. Only its assignment to a mixed profile varies.
        base = sum(score(a, d, 0) for a, d in left)
        gains = sorted(score(a, d, 1) - score(a, d, 0) for a, d in left)
        count = sum(m for m, d in free)
        return base + sum(gains[:count]), base + sum(gains[::-1][:count])
    # The replaced implicit baseline is keyed. Assign QAMC's anonymous grades.
    counts = Counter(min(2, a) for a, _ in left)

    @lru_cache(None)
    def visit(state):
        if not sum(state):
            return 0, 0
        mixed, d = free[len(free) - sum(state)]
        bounds = []
        for a, count in enumerate(state):
            if count:
                child = visit(state[:a] + (count - 1,) + state[a+1:])
                delta = score(a, d, mixed)
                bounds.append((delta + child[0], delta + child[1]))
        return min(lo for lo, hi in bounds), max(hi for lo, hi in bounds)

    return visit(tuple(counts[a] for a in range(3)))


def bounds(blocks, score, indexed=False):
    low = high = 0
    for block in blocks:
        free = []
        for q, i, m, a, d in block['rows']:
            if a is None:
                free.append((m, d))
            else:
                value = score(a, d, m)
                low += value
                high += value
        if not indexed:
            lo, hi = residual(block, free, score)
            low += lo
            high += hi
    return [low, high]


def grouped(blocks, mixed_only=False):
    totals = Counter()
    for block in blocks:
        for q, i, m, a, d in block['rows']:
            if a is not None and (m or not mixed_only):
                totals[q] += net(a, d, m)
    pos = sum(v > 0 for v in totals.values())
    neg = sum(v < 0 for v in totals.values())
    n = pos + neg
    tail = sum(comb(n, k) for k in range(min(pos, neg) + 1))
    return pos, neg, len(totals) - n, min(1, 2 * tail / 2**n)


def cluster_caps(blocks):
    """Each individual interval relaxes competition for the same unused rows."""
    limits = defaultdict(lambda: [0, 0])
    for b in blocks:
        for q, i, m, a, d in b['rows']:
            if a is not None:
                options = [net(a, d, m)]
            else:
                options = [net(x, y if d is None else d, m) for x, y in b['remaining']]
            limits[q][0] += min(options)
            limits[q][1] += max(options)
    return list(limits.values())


def flip_bound(limits, observed):
    """Uniform upper bound on the two-sided conditional group sign-flip tail.

    Conditional on other signs, averaging a convex function at x +/- c
    increases with the nonnegative magnitude c. Apply that inequality once
    per question with the convex majorant (abs(x)-t)_+/(observed-t).
    """
    dist = Counter({0: 1})
    for lo, hi in limits:
        cap = max(abs(lo), abs(hi))
        nxt = Counter()
        for x, count in dist.items():
            nxt[x - cap] += count
            nxt[x + cap] += count
        dist = nxt
    assert sum(dist.values()) == 2**len(limits)
    return min((Fraction(sum(max(0, abs(x)-t)*v for x, v in dist.items()),
                         (observed-t) * sum(dist.values())), t)
               for t in range(observed))


def selftest():
    # Check both recurrences by exhaustive assignment on small strata.
    for split in ['exp', 'imp']:
        for count in range(5):
            free = [(int(i < count), d if split == 'imp' else None)
                    for i, d in enumerate([0, 0, 1, 3])]
            left = [(a, d if split == 'exp' else None)
                    for a, d in [(0, 3), (1, 0), (3, 0), (0, 1)]]
            b = dict(split=split, remaining=left)
            for score in METRICS.values():
                scores = [sum(score(a, d if d is not None else y, m)
                              for (a, y), (m, d) in zip(perm, free))
                          for perm in permutations(left)]
                assert residual(b, free, score) == (min(scores), max(scores))


def validate(folder, blocks):
    load = lambda name: json.loads((folder / name).read_bytes())
    totals = load('qwen_full.json')['totals']
    fresh = load('des2gen_split.json')['rerun']['implicit_preference/multi']
    strata = {(b['t'], b['m']): b for b in load('strata.json')}
    freq = Counter(r[0] for b in blocks for r in b['rows'])
    assert len(freq) == 50 and len(blocks) == len(strata) == 18
    assert {(b['split'], b['n']) for b in blocks} == set(strata)
    for kind in ('explicit', 'implicit'):
        arm = kind[:3]
        track = kind + '_preference/multi'
        qerrs, derrs, ids = [], [], []
        for b in blocks:
            if b['split'] != arm:
                continue
            n = b['n']
            old = strata[arm, n]
            cells = b['rows']
            ids.extend(i for q, i, m, a, d in cells)
            assert len(b['remaining']) == sum(r[3] is None for r in cells)
            assert Counter((m, freq[q], a is not None) for q,i,m,a,d in cells) == Counter(
                (m, f, v is not None) for m, path, f, v in old['obs'])
            assert Counter((m, f, v[0], v[1] if arm == 'exp' else 0)
                           for m, path, f, v in old['obs'] if v is not None) == Counter(
                (m, freq[q], int(a == 0), int(d == 0) if arm == 'exp' else 0)
                for q, i, m, a, d in cells if a is not None)
            assert Counter((v[0], v[1] if arm == 'exp' else 0)
                           for v in old['left']) == Counter(
                (int(a == 0), int(d == 0)) for a, d in b['remaining'])
            for q, i, m, a, d in cells:
                if arm == 'imp':
                    assert fresh[i] == [i, n, n-d, int(d == 0)]
                else:
                    assert (d is None) == (a is None)
            for a, d in [(r[3], r[4]) for r in cells] + b['remaining']:
                for vals, err in [(qerrs, a), (derrs, d)]:
                    if err is not None:
                        assert 0 <= err <= n
                        vals.append(err)
        assert sorted(ids) == list(range(150))
        for name, values in [('QAMC', qerrs), ('DES2GEN', derrs)]:
            assert totals[name][track][:4] == [len(values), 803, 803-sum(values), values.count(0)]


def verify_release(folder, archive):
    """Check group membership, width and roles in public release order."""
    from zipfile import ZipFile
    revision = json.loads((folder / 'des2gen_split.json').read_bytes())['revision']
    blocks = json.loads((folder / 'refresh300.json').read_bytes())
    with ZipFile(archive) as z:
        items = {t[:3]: json.loads(z.read(
            f'RPEval-{revision}/benchmark_dataset/{t}_preference/multi_testset.json'))
            for t in ('explicit', 'implicit')}
    group = {}
    for b in blocks:
        for q, i, m, a, d in b['rows']:
            row = items[b['split']][i]
            assert group.setdefault(row['question'], q) == q
            roles = row['intent_type']
            assert 'A' in roles and len(roles) == b['n']
            assert m == int(set(roles) != {'A'})
    assert sorted(group.values()) == list(range(50))


def check(folder, blocks=None):
    if blocks is None:
        blocks = json.loads((folder / 'refresh300.json').read_bytes())
    selftest()
    validate(folder, blocks)
    stats = {k: bounds(blocks, f) for k, f in METRICS.items()}
    indexed = {k: bounds(blocks, f, True)[0] for k, f in METRICS.items()}
    assert stats['net'] == [76, 76] and stats['manynet'] == [40, 79]
    assert stats['mixednet'] == [4, 66]
    all_q, mixed_q = grouped(blocks), grouped(blocks, True)
    assert all_q[:3] == (20, 5, 21) and mixed_q[:3] == (12, 5, 18)
    limits = cluster_caps(blocks)
    omit10 = 76 - sum(sorted((max(hi, 0) for lo, hi in limits), reverse=True)[:10])
    p, threshold = flip_bound(limits, 76)
    assert omit10 == 9 and threshold == 65 and .04837 < p < .04838
    return dict(stats=stats, indexed=indexed, questions=all_q, mixed=mixed_q,
                leave_ten=omit10, flip_upper=float(p))


if __name__ == '__main__':
    here = Path(__file__).resolve().parent
    folder = here if (here / 'des2gen_split.json').is_file() else here.parents[2] / 'manuscript/revisions/v4.12'
    print(check(folder, json.loads((here / 'refresh300.json').read_bytes())))
