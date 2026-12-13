"""Sharp per-cell disagreement bounds for paired_switch_v1. Standard library only."""

import argparse
from itertools import product
import json
from pathlib import Path
from random import Random


def _validate(row):
    profiles = row['profiles']
    scores = row['scores']
    if len(profiles) != 2:
        raise ValueError('Each question needs two profiles')
    left, right = (p['delivery'] for p in profiles)
    if left.keys() != right.keys() or 'empty' not in left or left['empty'] != right['empty']:
        raise ValueError('Both profiles must share the arm names and Empty text')
    # Index n is a fixed zero for all undelivered slots, including a failed Empty.
    n = len(scores)
    deliveries = {}
    for arm in left:
        pair = left[arm], right[arm]
        if any(i is not None and (type(i) is not int or not 0 <= i < n) for i in pair):
            raise ValueError('Invalid text index')
        deliveries[arm] = tuple(n if i is None else i for i in pair)
    if not set(range(n)).issubset(i for pair in deliveries.values() for i in pair):
        raise ValueError('Unreferenced text in the pool')
    for text in scores:
        if len(text) != 2 or any(len(judge) != 2 for judge in text):
            raise ValueError('Expected scores[text][judge][profile], with two judges and profiles')
        if any(x is not None and (type(x) is not int or not 0 <= x <= 2)
               for judge in text for x in judge):
            raise ValueError('Grade must be 0, 1, 2 or null')
    return deliveries, scores


def _endpoints(scores, strict):
    def value(x):
        return int(x == 2) if strict else (x or 0) / 2

    def board(pick):
        return tuple(tuple(pick(value(a), value(b)) for a, b in zip(*text))
                     for text in scores) + ((0, 0),)

    return board(min), board(max)


def _witnesses(low, high):
    """Two extreme boards per ordered text pair suffice for all reported contrasts."""
    yield low
    yield high
    if low == high:
        return
    for a, b in product(range(len(low)), repeat=2):
        for chosen, other in ((high, low), (low, high)):
            yield tuple((chosen[i][0] if i == a else other[i][0],
                         chosen[i][1] if i == b else other[i][1]) for i in range(len(low)))


def _point(board, deliveries):
    actual = {arm: board[a][0] + board[b][1] for arm, (a, b) in deliveries.items()}
    base = actual['empty']

    def pool(ids):
        shared = max(sum(board[i]) for i in ids)
        separate = sum(max(board[i][p] for i in ids) for p in (0, 1))
        return {'B': base, 'S': shared, 'P': separate, 'S-B': shared - base,
                'P-S': separate - shared, 'P>S': int(separate > shared)}

    common = pool(range(len(board)))
    shared = common['S']
    arms = {}
    for arm, score in actual.items():
        if arm != 'empty':
            subset = set(deliveries['empty'] + deliveries[arm])
            arms[arm] = {'A': score, 'A-B': score - base, 'A-S': score - shared,
                         'A>S': int(score > shared), 'A<S': int(score < shared),
                         'restricted': pool(subset)}
    differences = {arm: actual['compiled'] - actual[arm] for arm in arms
                   if 'compiled' in actual and arm != 'compiled'}
    return {'common': common, 'arms': arms, 'compiled_minus': differences}


def _combine(rows, op):
    """Apply op to matching leaves of the nested result dictionaries."""
    if isinstance(rows[0], dict):
        return {k: _combine([r[k] for r in rows], op) for k in rows[0]}
    return op(rows)


def _range(points):
    return _combine(points, lambda xs: [min(xs), max(xs)])


def report(data):
    """Return attainable marginal ranges of totals, in normalized score units."""
    if not data:
        raise ValueError('Expected at least one question')
    rows = [_validate(row) for row in data]
    names = rows[0][0].keys()
    if any(deliveries.keys() != names for deliveries, _ in rows):
        raise ValueError('Arm names must be consistent across questions')
    cells = [pair for _, scores in rows for text in scores for pair in zip(*text)]
    coverage = {
        'questions': len(rows), 'profile_assignments': 2 * len(rows),
        'texts': len(cells) // 2, 'cells_per_judge': len(cells),
        'missing': [sum(pair[j] is None for pair in cells) for j in (0, 1)],
        'disputed': sum(a != b for a, b in cells if a is not None and b is not None),
        'variable_graded': sum((a or 0) != (b or 0) for a, b in cells),
        'variable_strict': sum((a == 2) != (b == 2) for a, b in cells),
        'undelivered': {k: sum(i == len(scores) for d, scores in rows for i in d[k])
                        for k in names},
    }
    result = {'coverage': coverage}
    for mode in ('graded', 'strict'):
        ranges = []
        for deliveries, scores in rows:
            low, high = _endpoints(scores, mode == 'strict')
            points = [_point(u, deliveries) for u in set(_witnesses(low, high))]
            ranges.append(_range(points))
        result[mode] = _combine(ranges, lambda xs: [sum(t) for t in zip(*xs)])
    return result


def _exhaustive(low, high):
    # Independent choices are made per text and profile, never per delivery.
    choices = [{a, b} for l, h in zip(low, high) for a, b in zip(l, h)]
    for flat in product(*choices):
        yield tuple(zip(flat[::2], flat[1::2]))


def self_test():
    def question(scores, empty, full, compiled):
        return {'scores': scores, 'profiles': [
            {'delivery': {'empty': empty, 'full': f, 'compiled': c}}
            for f, c in zip(full, compiled)]}

    good = question([[[0, 0], [0, 0]], [[2, 1], [2, 1]], [[0, 2], [0, 2]]],
                    0, (1, 1), (1, 2))
    failed = question([], None, (None, None), (None, None))
    test = report([good, failed])
    assert test['coverage']['cells_per_judge'] == 6
    assert test['coverage']['undelivered']['compiled'] == 2
    assert test['graded']['common']['P-S'] == [0.5, 0.5]
    assert test['strict']['common']['P-S'] == [1, 1]
    assert test['graded']['arms']['compiled']['A-S'] == [0.5, 0.5]
    assert test['strict']['compiled_minus']['full'] == [1, 1]
    # Both uniform resolutions have zero gap. A mixed resolution has gap one.
    disputed = question([[[0, 0], [2, 2]], [[0, 0], [2, 2]]], 0, (0, 0), (0, 1))
    both = report([disputed, good])
    assert both['graded']['common']['P-S'] == [0.5, 1.5]
    assert both['strict']['arms']['compiled']['A-S'] == [0, 2]

    rng = Random(47024)
    for _ in range(300):
        n = rng.randrange(1, 6)
        scores = [[[rng.choice([0, 1, 2, None]) for _ in range(2)]
                   for _ in range(2)] for _ in range(n)]
        ids = list(range(n)) + [rng.choice([None, *range(n)]) for _ in range(5 - n)]
        rng.shuffle(ids)
        case = question(scores, ids[0], ids[1:3], ids[3:5])
        deliveries, _ = _validate(case)
        actual = report([case])
        for mode in ('graded', 'strict'):
            boards = _exhaustive(*_endpoints(scores, mode == 'strict'))
            expected = _range([_point(u, deliveries) for u in boards])
            assert actual[mode] == expected
    print('Passed fixed checks and exhaustive resolutions on 300 random panels in both modes.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scores', nargs='?', type=Path, help='scores.json from collect.py')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        if not __debug__ or args.scores:
            parser.error('Run --self-test without a data file or Python optimization')
        self_test()
    elif args.scores:
        print(json.dumps(report(json.loads(args.scores.read_bytes())), indent=2))
    else:
        parser.error('Supply a score file or --self-test')
