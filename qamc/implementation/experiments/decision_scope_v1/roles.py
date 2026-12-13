"""Replay the effect of adding the prior reader's Support predictions.

Run python -B roles.py [--json]. Only committed, anonymized data are needed.
A = Ignore, B = Support, C = Drive. Each contrast is broad minus narrow.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

EXPERIMENTS = Path(__file__).resolve().parents[1]
MIXED = EXPERIMENTS / 'mixed_prior_v1'
MENUS = EXPERIMENTS / 'scope_grid_v1'
sys.path[:0] = [str(MIXED), str(MENUS)]
import analyze_grid
import paired_summary

QWEN, GLM = paired_summary.GRADERS
PANEL_HASH = 'c4567559e84ed34e4eee5ba47d3fdcbd82cc270fbde8f92c1d0d9a67495384fa'


def read(path):
    return json.loads(path.read_bytes())


def load_advice():
    rows = read(MIXED / 'mixed47.json')
    audit = paired_summary.summarize(rows)
    assert audit['coverage'] == dict(complete=46, plan=46, rank=47)
    assert audit['n'] == 47 and audit['d'] == 283
    # Bind public row, task digest and the ordered role sequence independently of order.
    panel = sorted((r['row'], r['question'], r['labels']) for r in rows)
    assert sha256(json.dumps(panel, separators=(',', ':')).encode()).hexdigest() == PANEL_HASH
    original = read(EXPERIMENTS / 'paired_advice_v1' / 'outcomes.json')
    lookup = {o['row']: o for o in original}
    assert len(original) == len(lookup) == 47 and lookup.keys() == {r['row'] for r in rows}
    missing = []
    for r in rows:
        orig = lookup[r['row']]
        assert orig['roles'] == r['labels'] and orig['qamc']['action'] == r['route']
        assert set(r['prior']) <= set('ABC')
        narrow, broad = (r['arms'][k] for k in ('drive', 'both'))
        assert narrow['input'] and broad['input']
        added = set(broad['seen']) - set(narrow['seen'])
        assert added == {i for i, t in enumerate(r['prior']) if t == 'B'}
        assert bool(added) == (broad['input'] != narrow['input'])
        for k, a in r['arms'].items():
            assert a['answer']
            missing.extend((r['row'], k, j) for j, v in a['grade'].items() if v is None)
    sub = read(MIXED / 'supplement92.json')
    assert missing == [(sub['row'], sub['arm'], sub['grader'])] == [(92, 'both', GLM)]
    arm = next(r for r in rows if r['row'] == sub['row'])['arms'][sub['arm']]
    assert sub['original_answer'] == arm['answer'] and sub['grade'] == [5, 0]
    return rows, sub


def compare(before, after):
    assert before.keys() == after.keys()
    wins = sorted(i for i in before if after[i] > before[i])
    losses = sorted(i for i in before if after[i] < before[i])
    assert sum(after.values()) - sum(before.values()) == len(wins) - len(losses)
    return dict(n=len(before), narrow=sum(before.values()), broad=sum(after.values()),
                wins=wins, losses=losses)


def summarize(rows, complete_only=False):
    extra = Counter()
    for r in rows:
        old = set(r['arms']['drive']['seen'])
        extra.update(r['labels'][i] for i in r['arms']['both']['seen'] if i not in old)
    out = dict(n=len(rows), added=[extra[k] for k in 'ABC'])
    for judge in (QWEN, GLM):
        before, after = {}, {}
        for r in rows:
            a, b = (r['arms'][k]['grade'][judge] for k in ('drive', 'both'))
            if complete_only and (a is None or b is None):
                continue
            before[r['row']], after[r['row']] = (a or [0, 0])[1], (b or [0, 0])[1]
        out[judge] = compare(before, after)
    for k in ('wins', 'losses'):
        out['shared_' + k] = sorted(set(out[QWEN][k]) & set(out[GLM][k]))
    return out


def groups(rows, complete_only=False):
    # Strata use the reader's predictions exclusively, before consulting outcomes.
    return {name: summarize([r for r in rows if select(r['prior'])], complete_only)
            for name, select in (
                ('all', lambda p: True),
                ('with_drive', lambda p: 'C' in p),
                ('no_drive', lambda p: 'C' not in p),
                ('one_each', lambda p: p.count('C') == p.count('B') == 1))}


def menus():
    # Rebuild the task, label permutation and lexicographic answer key for every side.
    rows = analyze_grid.validate(MENUS / 'decisions.json')
    assert len(rows) == 32
    sides = {k: {} for k in ('prior', 'broad')}
    extra, changed = Counter(), []
    for r in rows:
        p = r['ranks']
        assert len(p) == 4 and set(p) <= set('ABC') and 'C' in p
        narrow, broad = (r['arms'][k] for k in sides)
        assert all(a['request'] and a['answer'] for a in (narrow, broad))
        idx = (r['item'], r['side'])
        added = set(broad['visible']) - set(narrow['visible'])
        assert added == {'M' + str(i) for i, t in enumerate(p) if t == 'B'}
        assert bool(added) == (narrow['request'] != broad['request'])
        if added:
            assert p.count('B') == p.count('C') == 1
            changed.append(idx)
            extra.update(role for m, role in zip(broad['visible'], broad['roles']) if m in added)
        for k in sides:
            sides[k][idx] = int(r['arms'][k]['correct'])
    assert len(changed) == 17 and extra == {'secondary': 17}
    pairs = {k: {i: x[i, 0] * x[i, 1] for i in range(16)} for k, x in sides.items()}
    return dict(added=dict(extra), all=compare(*sides.values()), pairs=compare(*pairs.values()),
                one_each=compare(*({i: x[i] for i in changed} for x in sides.values())))


def counts(x):
    return (x['n'], x['narrow'], x['broad'], len(x['wins']), len(x['losses']))


def check():
    rows, sub = load_advice()
    assigned = groups(rows)
    complete = groups(rows, complete_only=True)
    row = next(r for r in rows if r['row'] == sub['row'])
    row['arms'][sub['arm']]['grade'][sub['grader']] = sub['grade']
    assert paired_summary.summarize(rows)['coverage']['complete'] == 47
    filled = groups(rows)
    assert assigned == filled  # The recovered answer has Macro 0, not zero correct positions.
    assert counts(complete['all'][GLM]) == (46, 40, 25, 2, 17)
    assert counts(complete['with_drive'][GLM]) == (29, 25, 10, 0, 15)
    assert complete['one_each'] == filled['one_each'] and complete['no_drive'] == filled['no_drive']
    for name, added, qwen, glm in (
            ('all', [80, 37, 3], (47, 34, 23, 4, 15), (47, 41, 25, 2, 18)),
            ('with_drive', [66, 14, 1], (30, 21, 9, 0, 12), (30, 26, 10, 0, 16)),
            ('no_drive', [14, 23, 2], (17, 13, 14, 4, 3), (17, 15, 15, 2, 2)),
            ('one_each', [4, 3, 0], (7, 6, 4, 0, 2), (7, 7, 5, 0, 2))):
        group = filled[name]
        assert group['added'] == added
        assert counts(group[QWEN]) == qwen and counts(group[GLM]) == glm
    assert filled['all']['shared_wins'] == [73, 128]
    assert filled['one_each']['shared_losses'] == [119, 130]
    examples = {}
    for r in rows:
        if r['row'] in (73, 128, 119, 130):
            extra = ''.join(y for y, p in zip(r['labels'], r['prior']) if p == 'B')
            examples[r['row']] = extra
            if r['row'] in (119, 130):
                n = len(r['labels'])
                assert all(r['arms'][k]['grade'][j] == [n - d, 1 - d]
                           for j in (QWEN, GLM) for d, k in enumerate(('drive', 'both')))
    assert examples == {73: 'ACBB', 128: 'C', 119: 'A', 130: 'B'}
    grid = menus()
    assert counts(grid['all']) == (32, 22, 32, 10, 0)
    assert counts(grid['pairs']) == (16, 6, 16, 10, 0)
    assert counts(grid['one_each']) == (17, 7, 17, 10, 0)
    return dict(filled=filled, original_assigned=assigned, original_complete=complete,
                added_examples=examples, menus=grid)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='Include all discordant IDs')
    args = parser.parse_args()
    result = check()
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print('Counts: n, narrow correct, broad correct, broad wins, broad losses')
        for k, x in result['filled'].items():
            print(k, 'added A/B/C', x['added'], 'Qwen', counts(x[QWEN]), 'GLM', counts(x[GLM]))
        print('Original assigned Macro equals recovered Macro.')
        for k in ('all', 'with_drive'):
            print('Original complete pairs', k, 'GLM', counts(result['original_complete'][k][GLM]))
        for k in ('all', 'one_each', 'pairs'):
            print('Menu', k, counts(result['menus'][k]))
        print('Added gold roles by example ID', result['added_examples'])
