"""Check two independent exports and summarize their ratings. Standard library only."""
from collections import Counter
from itertools import product
from pathlib import Path
import argparse
import json
import re

VERSION = 'advice24-v1'
MARKS = ('0', '1', '2', '?')
ARMS = ('empty', 'full', 'prior', 'records', 'compiled')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_fields(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'Duplicate JSON field or card ID')
    return obj


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_fields)


def token(s):
    return type(s) is str and bool(re.fullmatch('[0-9a-f]{32}', s))


def validate_key(key):
    require(key['version'] == VERSION, 'Unsupported key')
    sizes, deliveries, forms = key['sizes'], key['deliveries'], key['forms']
    require(len(sizes) == len(deliveries) == 24 and sum(sizes) == 156, 'Invalid panel size')
    expected = set()
    for i, (n, pair) in enumerate(zip(sizes, deliveries)):
        require(type(n) is int and 1 <= n <= 9 and len(pair) == 2, 'Invalid question')
        require(all(set(p) == set(ARMS) for p in pair), 'Invalid arm roster')
        ids = [v for p in pair for v in p.values() if v is not None]
        require(all(type(v) is int for v in ids) and set(ids) == set(range(n)), 'Bad draft index')
        require(pair[0]['empty'] == pair[1]['empty'], 'Mismatched baseline')
        expected.update(product([i], range(n), (0, 1)))
    require(len(forms) == 2 and len({f['form'] for f in forms}) == 2, 'Need distinct forms')
    seen = set()
    for f in forms:
        mapping = f['map']
        require(token(f['form']) and len(mapping) == 312 and all(map(token, mapping)), 'Bad form')
        require(not seen.intersection(mapping), 'Repeated card IDs')
        seen.update(mapping)
        links = list(mapping.values())
        require(all(type(v) is list and len(v) == 3 and all(type(i) is int for i in v)
                    for v in links), 'Invalid card linkage')
        require(set(map(tuple, links)) == expected, 'Duplicate or missing card linkage')


def unpack(form, answer):
    require(answer['version'] == VERSION and answer['form'] == form['form'], 'Wrong form')
    require(set(answer) == {'version', 'form', 'position', 'ratings'}, 'Unexpected export fields')
    require(answer['position'] in form['map'], 'Unknown saved position')
    marks = answer['ratings']
    require(type(marks) is dict and set(marks) == set(form['map']), 'Incomplete or unknown cards')
    result = {}
    for key, link in form['map'].items():
        row = marks[key]
        require(type(row) is dict and set(row) == {'mark', 'note'} and
                type(row['note']) is str and row['mark'] in MARKS, 'Blank or invalid rating')
        result[tuple(link)] = row['mark']
    return result


def agreement(a, b):
    counts = Counter((a[k], b[k]) for k in a)
    grid = [[counts[i, j] for j in MARKS] for i in MARKS]
    table = [r[:3] for r in grid[:3]]
    n = sum(map(sum, table))
    rows, cols = list(map(sum, table)), list(map(sum, zip(*table)))

    def kappa(distance):
        actual = sum(v * distance(i, j) for i, row in enumerate(table) for j, v in enumerate(row))
        chance = sum(x * y * distance(i, j) for i, x in enumerate(rows) for j, y in enumerate(cols))
        return 1 - n * actual / chance if chance else None

    return dict(cards=len(a), labels=MARKS, counts=grid, both_definite=n,
                uncertain=[sum(grid[3]), sum(row[3] for row in grid)],
                exact=sum(table[i][i] for i in range(3)) / n if n else None,
                kappa=kappa(lambda i, j: i != j), linear_kappa=kappa(lambda i, j: abs(i - j)))


def point(scores, pair):
    def value(t, i):
        return 0 if t is None else scores[t][i]
    b = sum(value(pair[i]['empty'], i) for i in (0, 1))
    s = max(map(sum, scores))
    p = sum(map(max, zip(*scores)))
    result = {'B': b, 'S': s, 'P': p, 'S-B': s - b, 'P-S': p - s, 'P>S': int(p > s)}
    for arm in ARMS[1:]:
        actual = sum(value(pair[i][arm], i) for i in (0, 1))
        result[arm + ' A'] = actual
        result[arm + ' A-S'] = actual - s
    return result


def bounds(scores, pair, ceilings=None):
    """Each unknown cell can vary over the entire scale, shared by all aliases."""
    lo = [[0 if x is None else x for x in row] for row in scores]
    hi = [[x if x is not None else (1 if ceilings is None else ceilings[t][p])
           for p, x in enumerate(row)] for t, row in enumerate(scores)]
    points = [point(lo, pair)]
    if lo != hi:
        points.append(point(hi, pair))
        # For any difference of two maxima over assignments, favor one winning
        # pair and disfavor all other cells. Reverse the choices for the minimum.
        # The extra index handles a missing delivery with constant score zero.
        for a, b in product(range(len(lo) + 1), repeat=2):
            for on, off in ((hi, lo), (lo, hi)):
                board = [[(on if t == a else off)[t][0], (on if t == b else off)[t][1]]
                         for t in range(len(lo))]
                points.append(point(board, pair))
    return {k: (min(m[k] for m in points), max(m[k] for m in points)) for k in points[0]}


def panel(marks, key, common, strict, caps=None):
    def scale(v):
        return None if v == '?' else int(v == '2') if strict else int(v) / 2

    complete, matched = Counter(), Counter()
    overall = {}
    done = 0
    for q, (n, pair) in enumerate(zip(key['sizes'], key['deliveries'])):
        scores = [[scale(marks[q, t, i]) for i in (0, 1)] for t in range(n)]
        if all(None not in row for row in scores):
            done += 1
            result = point(scores, pair)
            complete.update(result)
            if q in common:
                matched.update(result)
        ceilings = None if caps is None else [
            [scale(caps[q, t, i]) for i in (0, 1)] for t in range(n)]
        for k, (low, high) in bounds(scores, pair, ceilings).items():
            totals = overall.setdefault(k, [0, 0])
            totals[0] += low
            totals[1] += high
    return dict(complete_questions=done, complete_totals=dict(complete) if done else None,
                matched_totals=dict(matched) if common else None, all_question_bounds=overall)


def score(key, first, second):
    validate_key(key)
    submitted = {a['form']: a for a in (first, second)}
    require(set(submitted) == {f['form'] for f in key['forms']}, 'Need one export per form')
    a, b = (unpack(f, submitted[f['form']]) for f in key['forms'])
    common = set(range(24)) - {k[0] for k in a if '?' in (a[k], b[k])}
    lower = {k: '?' if '?' in (a[k], b[k]) else min(a[k], b[k]) for k in a}
    caps = {k: min('2' if v == '?' else v for v in (a[k], b[k])) for k in a}
    result = dict(questions=24, assignments=48, agreement=agreement(a, b),
                  common_complete_questions=len(common))
    for scale in ('graded', 'strict'):
        result[scale] = dict(reader_1=panel(a, key, common, scale == 'strict'),
                             reader_2=panel(b, key, common, scale == 'strict'),
                             lower=panel(lower, key, common, scale == 'strict', caps))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('key', 'first', 'second'):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    try:
        summary = score(read(args.key), read(args.first), read(args.second))
    except (ValueError, TypeError, KeyError, OSError):
        raise SystemExit('Rejected exports. Verify the key, two distinct forms and 312 marks per form.') from None
    print(json.dumps(summary, indent=2, allow_nan=False))
