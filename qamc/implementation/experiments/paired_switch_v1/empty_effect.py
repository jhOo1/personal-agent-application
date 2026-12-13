"""Compare advice drafts to a fixed sequence of no-history draws, offline."""

import argparse
from collections import Counter
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
from random import Random

import cross_eval
import pools

HERE = Path(__file__).resolve().parent
N, SEED, DRAWS = 24, 47024, 10_000
ARMS = ('empty', 'full', 'prior', 'records', 'compiled')
VIEWS = ('GLM', 'DeepSeek', 'G>D', 'D>G', 'Cross')
UNIT = cross_eval.UNIT  # exact integer units for half-credit and uniform ties up to nine
POOLS = ('M', 'E', 'C', 'F', 'E3', 'Ek')
COMPARISONS = (
    ('M', 'S', 'E', 'S'), ('E', 'S', 'E', 'B'), ('M', 'P', 'E', 'P'),
) + tuple((a, key, b, key) for key in ('S', 'P')
          for a, b in (('C', 'E3'), ('F', 'E3'), ('C', 'F'), ('C', 'Ek')))


def _check(scores, slots):
    if not slots or slots[0] is None:
        raise ValueError('The first slot must deliver the original Empty')
    ids = [t for t in slots if t is not None]
    if any(type(t) is not int for t in ids) or set(ids) != set(range(len(scores))):
        raise ValueError('Text indices must cover exactly the scored drafts')
    for text in scores:
        if len(text) != 2 or any(len(g) != 2 for g in text):
            raise ValueError('Expected scores[text][grader][profile]')
        if any(v is not None and (type(v) is not int or v not in (0, 1, 2))
               for g in text for v in g):
            raise ValueError('Expected a grade of 0, 1, 2 or null')


def _question(old, requests, new):
    """Return slots and distinct texts. Deduplicate only after fixing each prefix."""
    a, b = [p['delivery'] for p in old['profiles']]
    x, y = [p['request'] for p in requests['profiles']]
    if x['empty'] is None or a['empty'] != b['empty'] or x['empty'] != y['empty']:
        raise ValueError('Both sides must share the original Empty request and draft')
    calls = {}
    for arm in ARMS:
        for aliases, texts in ((x, a), (y, b)):
            r, t = aliases[arm], texts[arm]
            if r is None:
                if t is not None:
                    raise ValueError('A draft has no writer request')
                continue  # upstream failure did not spend a writer slot
            if calls.setdefault(r, t) != t:
                raise ValueError('Repeated request returned inconsistent draft IDs')
    m = tuple(calls.values())
    e = tuple(new['draws'])
    if not 4 <= len(m) <= 9 or len(e) != len(m):
        raise ValueError('Empty draws must match distinct submitted writer requests')
    _check(old['scores'], m)
    _check(new['scores'], e)
    if old['scores'][m[0]] != new['scores'][e[0]]:
        raise ValueError('First Empty scores differ from the original first-line grades')
    k = len({x['empty'], x['compiled'], y['compiled']} - {None})
    slots = dict(M=m, E=e, E3=e[:3], Ek=e[:k],
                 C=(m[0], a['compiled'], b['compiled']), F=(m[0], a['full'], b['full']))
    texts = {}
    for name, ids in slots.items():
        scores = (new if name.startswith('E') else old)['scores']
        texts[name] = [scores[t] for t in dict.fromkeys(ids) if t is not None]
    return slots, texts


def _panel(texts, strict=False):
    """All panels have Empty first. Deduplicated text IDs can have equal scores."""
    views = {}
    for j, name in enumerate(VIEWS[:2]):
        matrix = [tuple(UNIT * int(v == 2) if strict else (UNIT // 2) * (v or 0)
                        for v in t[j]) for t in texts]
        views[name] = dict(B=sum(matrix[0]), S=max(map(sum, matrix)),
                           P=sum(map(max, zip(*matrix))))
    # Apply each grader's maximizing choices to the other grader's intact matrix.
    # cross_eval averages equally over maximizing text IDs, then over directions.
    for name, values in zip(VIEWS[2:], cross_eval._question(0, texts, strict)):
        views[name] = dict(zip(('B', 'S', 'P'), values[:3]))
    return views


def _witnesses(mixed, empty):
    """Require one and the same text or ordered pair to pass both intact panels."""
    def clean(texts):
        return [tuple(tuple(v or 0 for v in g) for g in t) for t in texts]

    def best(texts):
        return [max(sum(t[j]) for t in texts) for j in (0, 1)]

    def split(texts):
        shared = best(texts)
        return any(all(a[j][0] + b[j][1] > shared[j] for j in (0, 1))
                   for a, b in product(texts, repeat=2))

    def guaranteed_pareto(t, refs):
        low = tuple(map(min, zip(*t)))
        for ref in refs:
            high = tuple(map(max, zip(*ref)))
            if any(a < b for a, b in zip(low, high)) or sum(low) <= sum(high):
                return False
        return True

    m, e = clean(mixed), clean(empty)
    thresholds = best(e)
    return dict(
        shared=any(all(sum(t[j]) > thresholds[j] for j in (0, 1)) for t in m),
        lower_total=any(min(map(sum, t)) > max(thresholds) for t in m),
        pair_M=split(m), pair_E=split(e),
        pareto_B=any(guaranteed_pareto(t, e[:1]) for t in m),
        pareto_E=any(guaranteed_pareto(t, e) for t in m),
    )


def _bootstrap():
    rng = Random(SEED)
    draws = [rng.choices(range(N), k=N) for _ in range(DRAWS)]

    @lru_cache(maxsize=None)
    def ci(column):
        if len(set(column)) == 1:
            return [sum(column) / UNIT] * 2
        totals = sorted(sum(column[i] for i in draw) for draw in draws)
        return [totals[249] / UNIT, totals[9749] / UNIT]
    return ci


def _compare(panels, contrast, ci):
    left, x, right, y = contrast
    out = {}
    for view in VIEWS:
        pairs = [(p[left][view][x], p[right][view][y]) for p in panels]
        differences = tuple(a - b for a, b in pairs)
        out[view] = dict(left=sum(a for a, b in pairs) / UNIT,
                         right=sum(b for a, b in pairs) / UNIT,
                         delta=sum(differences) / UNIT, ci=ci(differences),
                         wtl=[sum(v > 0 for v in differences), differences.count(0),
                              sum(v < 0 for v in differences)])
    return out


def _coverage(groups, name):
    slots = [s[name] for s, _ in groups]
    per_question = [t[name] for _, t in groups]
    texts = [t for pool in per_question for t in pool]
    return dict(slots=sum(map(len, slots)), delivered=sum(t is not None for s in slots for t in s),
                distinct=len(texts), complete=sum(None not in s for s in slots),
                missing=[sum(v is None for t in texts for v in t[j]) for j in (0, 1)],
                ready=[sum(any(t[j][0] == t[j][1] == 2 for t in q) for q in per_question)
                       for j in (0, 1)],
                full_profiles=[sum(any(t[j][i] == 2 for t in q)
                                   for q in per_question for i in (0, 1)) for j in (0, 1)],
                ready_both=sum(any(all(v == 2 for g in t for v in g) for t in q)
                               for q in per_question))


def report(data, original=None, requests=None):
    """Read only the supplied repeat ledger and the two frozen input panels."""
    if original is None:
        original = pools.read()[1]
    if requests is None:
        requests = json.loads((HERE / 'advice_inputs.json').read_bytes())['questions']
    if not isinstance(data, list) or not len(data) == len(original) == len(requests) == N:
        raise ValueError('Expected 24 question dictionaries in roster order')
    groups = []
    for i, triple in enumerate(zip(original, requests, data)):
        try:
            groups.append(_question(*triple))
        except (KeyError, ValueError, TypeError, IndexError) as err:
            raise ValueError(f'Question {i} (zero-based): {err}') from err
    coverage = {name: _coverage(groups, name) for name in POOLS}
    if coverage['M']['slots'] != 156:
        raise ValueError('Expected 156 original writer requests')
    ci = _bootstrap()
    graded = [{k: _panel(v) for k, v in t.items()} for _, t in groups]
    strict = [{k: _panel(t[k], True) for k in ('M', 'E')} for _, t in groups]
    contrasts = {}
    for a, x, b, y in COMPARISONS:
        label = 'S_E-B' if y == 'B' else f'{x}_{a}-{y}_{b}'
        contrasts[label] = _compare(graded, (a, x, b, y), ci)
    contrasts['strict S_M-S_E'] = _compare(strict, COMPARISONS[0], ci)
    witnesses = [_witnesses(t['M'], t['E']) for _, t in groups]
    events = {name: [i for i, q in enumerate(witnesses) if q[name]] for name in witnesses[0]}
    for name in ('shared', 'lower_total', 'pareto_B', 'pareto_E'):
        events[name + '_and_pair_M'] = sorted(set(events[name]) & set(events['pair_M']))
    return dict(coverage=coverage, contrasts=contrasts, events=events,
                k=dict(sorted(Counter(len(s['Ek']) for s, _ in groups).items())))


def display(result):
    print('M mixed, E Empty repeats, C/F original Compiled/Full + Empty, E3/Ek fixed prefixes.')
    print('k = distinct C requests incl. Empty. Questions by k', result['k'])
    print('Pool  Delivered  Rate    All slots   Texts   Missing G/D   Full G/D of 48   Shared full G/D/both of 24')
    for name, c in result['coverage'].items():
        n, d = c['slots'], c['delivered']
        ready = '/'.join(map(str, c['ready'] + [c['ready_both']]))
        full = '/'.join(map(str, c['full_profiles']))
        print(f"{name:4} {d:4}/{n:<4} {d/n:6.1%}   {c['complete']:2}/{N}        {c['distinct']:3}"
              f"       {c['missing'][0]:2}/{c['missing'][1]:<2}         {full:>5}               {ready}")
    print('Totals /48 and differences [paired 95% CI], wins/ties/losses by question.')
    print('Cross averages both directions per question. G>D selects with GLM, scores with DeepSeek.')
    print('Contrast         Panel        Left   Right   Delta          95% CI       W/T/L    G>D / D>G delta')
    for key, values in result['contrasts'].items():
        for view, v in values.items():
            if view in VIEWS[2:4]:
                continue
            label = key if view == VIEWS[0] else ''
            lo, hi = v['ci']
            directions = (f"  {values['G>D']['delta']:+6.2f} / {values['D>G']['delta']:+6.2f}"
                          if view == 'Cross' else '')
            print(f"{label:16} {view:10} {v['left']:6.2f} {v['right']:7.2f} {v['delta']:+7.2f}"
                  f"   [{lo:6.2f}, {hi:6.2f}]   {'/'.join(map(str, v['wtl'])):>8}{directions}")
    print('Same witnesses on both graded panels, zero-based question positions.')
    for key in ('shared', 'lower_total', 'pair_M', 'pair_E', 'pareto_B', 'pareto_E'):
        ids = result['events'][key]
        overlap = result['events'].get(key + '_and_pair_M')
        extra = '' if overlap is None else f' & pair_M {len(overlap)} {overlap}'
        print(f'{key:12} {len(ids):2} {ids}{extra}')
    print('shared compares one M text to each judge\'s own best E. lower_total uses min(M) > max(E).')
    print('pair_M/E beats every shared text within that pool. pareto_B/E requires lower cell scores')
    print('to weakly improve both profiles and strictly improve the sum vs upper cells of B/every E.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path, help='24 ordered Empty pools, each with scores and draws')
    args = parser.parse_args()
    display(report(json.loads(args.ledger.read_bytes())))
