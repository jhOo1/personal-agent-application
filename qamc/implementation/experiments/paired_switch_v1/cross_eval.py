"""Evaluate response choices under a second grader using anonymous ratings only."""

import argparse
import json
from math import lcm
from pathlib import Path
from random import Random

QUESTIONS = 24
SEED = 47024
DRAWS = 10_000
METRICS = ('B', 'S', 'P', 'S-B', 'P-S')
DIRECTIONS = ('GLM_to_DeepSeek', 'DeepSeek_to_GLM', 'mean')
# Exact half-credit, uniform ties over 1..9 texts, and the mean of both directions.
UNIT = 4 * lcm(*range(1, 10))


def _read(row):
    scores = row['scores']
    if len(row['profiles']) != 2 or len(scores) > 9:
        raise ValueError('Expected two profiles and at most nine distinct texts')
    left, right = (p['delivery'] for p in row['profiles'])
    if left.keys() != right.keys() or 'empty' not in left or left['empty'] != right['empty']:
        raise ValueError('Expected matching arm names and one shared Empty index')
    ids = [i for d in (left, right) for i in d.values() if i is not None]
    if any(type(i) is not int for i in ids) or set(ids) != set(range(len(scores))):
        raise ValueError('Text indices must cover exactly the delivered pool')
    for text in scores:
        if len(text) != 2 or any(len(g) != 2 for g in text):
            raise ValueError('Expected scores[text][grader][profile] of shape n x 2 x 2')
        if any(x is not None and (type(x) is not int or x not in (0, 1, 2))
               for g in text for x in g):
            raise ValueError('Grade must be 0, 1, 2 or null')
    return left['empty'], scores


def _ties(selection):
    best = max(selection)
    return [i for i, s in enumerate(selection) if s == best]


def _direction(empty, select, evaluate):
    """Select using one matrix and average the other matrix over the tied texts."""
    if not select:
        return (0,) * len(METRICS)
    base = 0 if empty is None else sum(evaluate[empty])
    shared = _ties([sum(t) for t in select])
    s = sum(sum(evaluate[t]) for t in shared) // len(shared)
    p = 0
    for user in (0, 1):
        winners = _ties([t[user] for t in select])
        p += sum(evaluate[t][user] for t in winners) // len(winners)
    return base, s, p, s - base, p - s


def _question(empty, scores, strict):
    def scale(x):
        return UNIT * int(x == 2) if strict else (UNIT // 2) * (x or 0)

    glm, ds = [[tuple(map(scale, t[j])) for t in scores] for j in (0, 1)]
    forward = _direction(empty, glm, ds)
    reverse = _direction(empty, ds, glm)
    mean = tuple((a + b) // 2 for a, b in zip(forward, reverse))
    return forward, reverse, mean


def _summary(points, draws):
    totals, intervals = {}, {}
    for key, column in zip(METRICS, zip(*points)):
        totals[key] = sum(column) / UNIT
        values = sorted(sum(column[i] for i in draw) for draw in draws)
        intervals[key] = [values[249] / UNIT, values[9749] / UNIT]
    return dict(totals, intervals=intervals)


def report(data):
    """Aggregate both directions and their paired average over 48 assignments."""
    if len(data) != QUESTIONS:
        raise ValueError('Expected 24 questions, including any with failed deliveries')
    rows = [_read(row) for row in data]
    rng = Random(SEED)
    draws = [rng.choices(range(QUESTIONS), k=QUESTIONS) for _ in range(DRAWS)]
    result = dict(questions=QUESTIONS, profile_assignments=2 * QUESTIONS,
                  seed=SEED, resamples=DRAWS)
    for scale in ('graded', 'strict'):
        panel = [_question(empty, scores, scale == 'strict') for empty, scores in rows]
        result[scale] = {name: _summary(points, draws)
                         for name, points in zip(DIRECTIONS, zip(*panel))}
    return result


def _check_cartesian():
    """Compare profile-wise ties to enumeration of every ordered delivery pair."""
    from fractions import Fraction
    from itertools import product

    rng = Random(4884)
    for k in range(500):
        n = k % 9 + 1
        scores = [[[rng.choice((0, 1, 2, None)) for _ in range(2)]
                   for _ in range(2)] for _ in range(n)]
        empty = rng.choice([None, *range(n)])
        for strict in (False, True):
            def value(pair, grader):
                raw = [scores[t][grader][p] for p, t in enumerate(pair)]
                return sum(Fraction(x == 2) if strict else Fraction(x or 0, 2) for x in raw)

            a, b, mean = _question(empty, scores, strict)
            assert all(x + y == 2 * z for x, y, z in zip(a, b, mean))
            for j, observed in enumerate((a, b)):
                def check(pairs):
                    table = [(value(pair, j), value(pair, 1 - j)) for pair in pairs]
                    best = max(x for x, _ in table)
                    tied = [y for x, y in table if x == best]
                    return sum(tied) / len(tied)

                baseline = 0 if empty is None else value((empty, empty), 1 - j)
                s = check((i, i) for i in range(n))
                p = check(product(range(n), repeat=2))
                assert [Fraction(x, UNIT) for x in observed] == [baseline, s, p, s - baseline, p - s]


def self_test():
    def case(scores, empty, pair):
        # Repeated deliveries of one text must not add weight to a tie.
        return dict(scores=scores, profiles=[dict(delivery=dict(
            empty=empty, full=i, prior=i, records=pair[0], compiled=pair[0])) for i in pair])

    # Three-way shared tie. Separate choices both fail under the other grader.
    row = case([[[2, 0], [0, 0]], [[1, 1], [2, 2]], [[0, 2], [0, 0]]], 0, (1, 2))
    a, b, m = _question(*_read(row), False)
    v = 2 * UNIT // 3
    assert a == (0, v, 0, v, -v) and b == (UNIT, UNIT, UNIT, 0, 0)
    assert m[-1] == -v // 2
    a, b, _ = _question(*_read(row), True)
    assert a == (0, 0, 0, 0, 0) and b == (UNIT, 0, 0, -UNIT, 0)

    # Each profile has a different two-way tie.
    row = case([[[2, 0], [0, 2]], [[2, 2], [1, 0]], [[0, 2], [0, 2]]], 0, (1, 2))
    assert _question(*_read(row), False)[0] == (
        UNIT, UNIT // 2, 3 * UNIT // 4, -UNIT // 2, UNIT // 4)
    assert _question(*_read(row), True)[0] == (UNIT, 0, UNIT // 2, -UNIT, UNIT // 2)

    # All selector scores tie at zero. Failed Empty must not enter the text pool.
    row = case([[[None, 0], [2, 2]], [[0, None], [None, 0]]], None, (0, 1))
    assert _question(*_read(row), False)[0] == (0, UNIT, UNIT, UNIT, 0)
    failed = case([], None, (None, None))
    assert _question(*_read(failed), True) == ((0,) * 5,) * 3

    # Opposite directions vary, yet every question has mean utility exactly one.
    panel = [case([[[0, 0], [2, 2]]], 0, (0, 0)),
             case([[[2, 2], [0, 0]]], 0, (0, 0))] * 12
    result = report(panel)
    assert result['profile_assignments'] == 48 and result['graded'] == result['strict']
    for key in ('B', 'S', 'P'):
        assert result['graded']['mean'][key] == 24
        assert result['graded']['mean']['intervals'][key] == [24, 24]
        lo, hi = result['graded'][DIRECTIONS[0]]['intervals'][key]
        assert lo < 24 < hi
    assert result['strict']['mean']['intervals']['P-S'] == [0, 0]
    _check_cartesian()
    print('Passed fixed tests and 500 synthetic matrices with exhaustive pair selection.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path(__file__).with_name('ratings.json'))
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        if not __debug__:
            parser.error('Run --self-test without Python optimization')
        self_test()
    else:
        print(json.dumps(report(json.loads(args.input.read_bytes())), indent=2))
