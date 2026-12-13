"""Offline personal benefit checks for two recipients and two graders.

Call summarize(panel) for the 24 questions in roster order. Run
python -B benefit.py [panel.json] to print JSON. With no argument, read only
the anonymous first study and compare both fixed no-history prefixes.

Each slot is a local text index or None. Each text has scores[grader][recipient].
A question passes once if a single delivered text certifies the event. The
beneficiary need not be the writer's intended recipient. Repeat slots have
an index order only. Their paired comparisons use that order as recorded.
"""

import argparse
from collections import Counter
import json
from math import comb
from pathlib import Path
from random import Random
import sys


N, SEED, DRAWS = 24, 47024, 10_000
ARMS = ('compiled', 'full', 'prior', 'records', 'repeat')
EVENTS = ('gain', 'benefit', 'both', 'no_zero', 'full', 'harm', 'dispute')
PAIRS = ('beat_shared', 'beat_swap')
OLD = Path(__file__).resolve().parent.parent / 'paired_switch_v1'


def _validate(row):
    slots, scores = row['slots'], row['scores']
    seq = (list, tuple)
    if not isinstance(slots, dict) or not isinstance(scores, seq):
        raise ValueError('Expected slots dictionary and score array')
    for name in ('empty', *ARMS):
        ids = slots[name]
        if not isinstance(ids, seq) or len(ids) != (1 if name == 'empty' else 2):
            raise ValueError(f'Invalid slot count for {name}')
        if any(t is not None and (type(t) is not int or not 0 <= t < len(scores)) for t in ids):
            raise ValueError(f'Invalid text index for {name}')
    for s in scores:
        if not isinstance(s, seq) or len(s) != 2 or any(
                not isinstance(g, seq) or len(g) != 2 for g in s):
            raise ValueError('Expected scores[text][grader][recipient] with shape n x 2 x 2')
        if any(x is not None and (type(x) is not int or x not in (0, 1, 2))
               for g in s for x in g):
            raise ValueError('Expected a grade of 0, 1, 2 or null')


def _events(base, text):
    """Called only on two complete 2 x 2 matrices. All grades stay paired."""
    changes = [[text[j][i] - base[j][i] for j in (0, 1)] for i in (0, 1)]
    better = [i for i in (0, 1) if min(changes[i]) > 0]
    if not better:
        return ()
    other = changes[1 - better[0]]
    if max(other) < 0:
        return ('gain', 'harm')
    if min(other) < 0:
        return ('gain', 'dispute')
    events = ['gain', 'benefit']
    if len(better) == 2:
        events.append('both')
    lowest = min(min(g) for g in text)
    if lowest > 0:
        events.append('no_zero')
    if lowest == 2:
        events.append('full')
    return events


def _arm(panel, name):
    counts = Counter()
    drafts = dict.fromkeys(EVENTS, 0)
    indices = {k: [] for k in (*EVENTS, *PAIRS)}
    for q, row in enumerate(panel):
        slots, scores = row['slots'], row['scores']
        e, = slots['empty']
        a, b = slots[name]

        def complete(t):
            return t is not None and all(None not in g for g in scores[t])

        # Identical text IDs are aliases. Equal scores do not imply equal texts.
        delivered = [t for t in (a, b) if t is not None]
        unique = set(delivered)
        counts['delivered'] += len(delivered)
        counts['distinct'] += len(unique)
        counts['empty_alias_slots'] += delivered.count(e)
        unique.discard(e)
        counts['distinct_nonbaseline'] += len(unique)
        hits = set()
        for t in unique:
            if not complete(e) or not complete(t):
                counts['unscored_comparisons'] += 1
                continue
            for event in _events(scores[e], scores[t]):
                drafts[event] += 1
                hits.add(event)

        # A swap uses only the two delivered texts. Beating all three shared
        # options also requires the original Empty. Never optimize the order.
        if complete(a) and complete(b):
            counts['swap_evaluable'] += 1
            own = [scores[a][j][0] + scores[b][j][1] for j in (0, 1)]
            if all(own[j] > scores[b][j][0] + scores[a][j][1] for j in (0, 1)):
                hits.add('beat_swap')
            if complete(e):
                counts['shared_evaluable'] += 1
                if all(own[j] > sum(scores[t][j]) for j in (0, 1) for t in (e, a, b)):
                    hits.add('beat_shared')
        for event in hits:
            indices[event].append(q)
    coverage = {k: counts[k] for k in (
        'delivered', 'distinct', 'empty_alias_slots', 'distinct_nonbaseline',
        'unscored_comparisons', 'swap_evaluable', 'shared_evaluable')}
    return dict(coverage=coverage, drafts=drafts, indices=indices,
                questions={k: len(v) for k, v in indices.items()})


def _paired(left, right):
    """Exact two-sided McNemar test and percentile CI in question counts."""
    left, right = set(left), set(right)
    wins, losses = len(left - right), len(right - left)
    n = wins + losses
    tail = sum(comb(n, i) for i in range(min(wins, losses) + 1))
    p = min(1.0, 2 * tail / (2 ** n))
    diff = [int(i in left) - int(i in right) for i in range(N)]
    rng = Random(SEED)
    sample = sorted(sum(rng.choices(diff, k=N)) for _ in range(DRAWS))
    # Rows = Compiled pass/fail, columns = Repeat pass/fail.
    table = [[len(left & right), wins], [losses, N - len(left | right)]]
    return dict(compiled=len(left), repeat=len(right), table=table, wins=wins, ties=N-n,
                losses=losses, p=p, delta=sum(diff), ci95=[sample[249], sample[9749]],
                draws=DRAWS, seed=SEED)


def summarize(panel):
    """Give counts per distinct draft and per question, with zero-based indices.

    Gain requires a common strict beneficiary under both graders. It partitions
    into benefit (other never down), harm (other down twice), and dispute
    (other down once). Both requires two strict gains. No_zero and full
    further require benefit with all four final grades >= 1 or = 2.
    Different drafts can witness different events on the same question.
    Incomplete comparisons cannot certify an event. All 24 questions enter
    the binary paired test.
    Its table has Compiled rows and Repeat columns, both ordered pass, fail.
    """
    if not isinstance(panel, list) or len(panel) != N:
        raise ValueError('Expected 24 questions')
    for i, row in enumerate(panel):
        try:
            _validate(row)
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(f'Question {i} (zero-based): {exc}') from exc
    arms = {name: _arm(panel, name) for name in ARMS}
    comparison = _paired(*(arms[name]['indices']['benefit'] for name in ('compiled', 'repeat')))
    missing_empty = sum(row['slots']['empty'][0] is None for row in panel)
    missing_grades = [sum(v is None for row in panel for t in row['scores'] for v in t[j])
                      for j in (0, 1)]
    return dict(questions=N, missing_empty=missing_empty, missing_grades=missing_grades,
                arms=arms, compiled_vs_repeat=comparison)


def _original_row(old, draws, prefix):
    """Preserve the original Empty alias, then remap the repeat pool locally."""
    scores = list(old['scores'])
    e = old['profiles'][0]['delivery']['empty']
    slots = {k: [p['delivery'][k] for p in old['profiles']] for k in ARMS[:-1]}
    slots['empty'] = [e]
    links = {prefix[0]: e, None: None}
    repeat = []
    for t in prefix[1:]:
        if t not in links:
            links[t] = len(scores)
            scores.append(draws['scores'][t])
        repeat.append(links[t])
    # Ek may supply zero or one extra draw. Do not borrow later draws.
    slots['repeat'] = repeat + [None] * (2 - len(repeat))
    return dict(scores=scores, slots=slots)


def original():
    """Use the frozen first-line grades and original request-matching rule."""
    sys.path.insert(0, str(OLD))
    try:
        import empty_effect
    finally:
        sys.path.pop(0)
    old = empty_effect.pools.read()[1]
    requests = json.loads((OLD / 'advice_inputs.json').read_bytes())['questions']
    draws = json.loads((OLD / 'empty.json').read_bytes())
    prefixes = [empty_effect._question(*triple)[0]
                for triple in zip(old, requests, draws, strict=True)]
    result = {}
    for label, key in (('physical', 'Ek'), ('three_slots', 'E3')):
        panel = [_original_row(row, repeat, slots[key])
                 for row, repeat, slots in zip(old, draws, prefixes, strict=True)]
        result[label] = summarize(panel)
        result[label]['compiled_requests_including_empty'] = sum(len(s['Ek']) for s in prefixes)
        result[label]['repeat_requests_including_empty'] = sum(len(s[key]) for s in prefixes)
        result[label]['unused_repeat_slots'] = sum(3 - len(s[key]) for s in prefixes)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', type=Path, nargs='?')
    args = parser.parse_args()
    output = original() if args.panel is None else summarize(json.loads(args.panel.read_bytes()))
    print(json.dumps(output, indent=2, allow_nan=False))
