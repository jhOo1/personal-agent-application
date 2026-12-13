"""Synthetic tests only. Run python -B -m unittest test_empty_effect."""

from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
from io import StringIO
from itertools import product
from random import Random
import unittest

import empty_effect as ee


def text(a, b):
    return [[a, b], [a, b]]


def question(n=6, k=3):
    """The repeated Empty ID in slot 3 must not be replaced by slot 4."""
    c = {1: (0, 0), 2: (0, 3), 3: (3, 4)}[k]
    sides = [dict(empty=0, full=i+1, compiled=c[i], prior=3+i,
                  records=min(n-1, 5+i)) for i in (0, 1)]
    original = dict(profiles=[dict(delivery=t.copy()) for t in sides],
                    scores=[text(0, 0), text(1, 1), text(2, 0), text(0, 2)]
                           + [text(0, 0) for _ in range(n-4)])
    requests = dict(profiles=[dict(request=t) for t in sides])
    repeated = dict(draws=[0, None, 0] + [1] * (n-3),
                    scores=[text(0, 0), text(0, 1)])
    return original, requests, repeated


class EmptyControl(unittest.TestCase):
    def test_fixed_prefix_and_aliases(self):
        for k in (1, 2, 3):
            old, request, new = question(k=k)
            slots, groups = ee._question(old, request, new)
            self.assertEqual(slots['E3'], (0, None, 0))
            self.assertEqual(slots['Ek'], (0, None, 0)[:k])
            self.assertEqual(len(groups['M']), 6)
            self.assertEqual(len(groups['C']), k)
            self.assertEqual(groups['E3'], [text(0, 0)])
            self.assertEqual(groups['E'], new['scores'])
            self.assertEqual(groups['Ek'], [text(0, 0)])
        # No writer request was sent for this missing prior. The same ID
        # still occurs in another arm, so the budget is unchanged.
        old, request, new = question(k=3)
        old['profiles'][0]['delivery']['prior'] = None
        request['profiles'][0]['request']['prior'] = None
        self.assertEqual(len(ee._question(old, request, new)[0]['M']), 6)

    def test_validation(self):
        old, request, new = question()
        for draws in ([0, 1, 1], [None, 1, 0, 0, 0, 0], [0]*6,
                      [0, 1, False, 0, 0, 0], [0, 1, -1, 0, 0, 0]):
            with self.assertRaises(ValueError):
                ee._question(old, request, dict(new, draws=draws))
        for bad in ([text(0, 1), text(1, 1)], [text(0, 0), text(3, 0)],
                    [text(0, 0), [[0, 1]]]):
            with self.assertRaises(ValueError):
                ee._question(old, request, dict(new, scores=bad))
        request['profiles'][1]['request']['full'] = 1
        with self.assertRaises(ValueError):
            ee._question(old, request, new)
        with self.assertRaises(ValueError):
            ee.report([], [], [])

    def test_cross_grader_ties_and_missing_cells(self):
        old, request, new = question()
        new['scores'] = [text(0, 0), [[2, 0], [2, 1]],
                         [[1, 1], [0, None]], [[1, 1], [2, 2]]]
        new['draws'] = [0, 1, 1, 2, None, 3]
        slots, groups = ee._question(old, request, new)
        scored = ee._panel(groups['E'])
        self.assertEqual(Fraction(scored['G>D']['S'], ee.UNIT), Fraction(7, 6))
        self.assertEqual(scored['D>G']['S'], ee.UNIT)
        self.assertEqual(Fraction(scored['Cross']['S'], ee.UNIT), Fraction(13, 12))
        self.assertEqual(ee._coverage([(slots, groups)], 'E')['missing'], [0, 1])
        # Separate output IDs count even when their four ratings coincide.
        new['scores'].append(deepcopy(new['scores'][2]))
        new['draws'][2] = 4
        group = ee._question(old, request, new)[1]['E']
        self.assertEqual(Fraction(ee._panel(group)['G>D']['S'], ee.UNIT), Fraction(7, 8))

    def test_common_witness_requires_identical_choices(self):
        e = [text(1, 1)]
        m = e + [[[2, 2], [0, 0]], [[0, 0], [2, 2]]]
        self.assertFalse(ee._witnesses(m, e)['shared'])
        # Each panel strictly prefers a split, but the winning orders disagree.
        m = [text(0, 0), [[2, 0], [0, 2]], [[0, 2], [2, 0]]]
        self.assertFalse(ee._witnesses(m, m[:1])['pair_M'])
        e = [[[0, 0], [1, 1]]]
        w = ee._witnesses(e + [[[0, 1], [1, 2]]], e)
        self.assertTrue(w['shared'])
        self.assertFalse(w['lower_total'])
        w = ee._witnesses([text(2, 0), text(0, 2)], [text(1, 0)])
        self.assertTrue(w['pair_M'] and w['shared'] and w['pareto_E'])
        self.assertFalse(w['pair_E'])

    def test_random_cross_check_against_direct_cartesian_selection(self):
        rng = Random(54321)
        for i in range(54):
            n = i % 9 + 1
            drafts = [[[rng.choice([0, 1, 2, None]) for _ in range(2)]
                       for _ in range(2)] for _ in range(n)]
            for strict in (True, False):
                panel = ee._panel(drafts, strict)

                def value(pair, j):
                    raw = [drafts[t][j][p] for p, t in enumerate(pair)]
                    return sum(Fraction(v == 2) if strict else Fraction(v or 0, 2)
                               for v in raw)

                for x, allowed in [('S', [(t, t) for t in range(n)]),
                                   ('P', list(product(range(n), repeat=2)))]:
                    values = []
                    for j in (0, 1):
                        best = max(value(d, j) for d in allowed)
                        ties = [value(d, 1-j) for d in allowed if value(d, j) == best]
                        values.append(sum(ties) / len(ties))
                        self.assertEqual(Fraction(panel[ee.VIEWS[j]][x], ee.UNIT), best)
                    self.assertEqual(Fraction(panel['Cross'][x], ee.UNIT), sum(values) / 2)

    def test_full_report(self):
        rows = [question(6 + (i % 2), 1 + (i % 3)) for i in range(24)]
        old, ids, new = map(list, zip(*rows))
        stored = deepcopy(rows)
        out = ee.report(new, old, ids)
        self.assertEqual(rows, stored)
        self.assertEqual(out['k'], {1: 8, 2: 8, 3: 8})
        self.assertEqual(out['coverage']['E']['slots'], 156)
        self.assertEqual(out['coverage']['E']['delivered'], 132)
        self.assertEqual(out['coverage']['E']['distinct'], 48)
        self.assertEqual(out['coverage']['M']['full_profiles'], [48, 48])
        self.assertEqual(out['coverage']['M']['ready_both'], 0)
        self.assertEqual(out['coverage']['Ek']['slots'], 48)
        self.assertEqual(out['events']['shared_and_pair_M'], list(range(24)))
        for key, delta in [('S_M-S_E', 12), ('S_E-B', 12),
                           ('P_M-P_E', 36), ('strict S_M-S_E', 24)]:
            for view in ee.VIEWS:
                col = out['contrasts'][key][view]
                self.assertEqual((col['delta'], col['wtl']), (delta, [24, 0, 0]))
                self.assertEqual(col['ci'], [delta, delta])
        self.assertEqual(out['contrasts']['S_C-S_F']['GLM']['wtl'], [0, 16, 8])
        buf = StringIO()
        with redirect_stdout(buf):
            ee.display(out)
        self.assertIn('strict S_M-S_E', buf.getvalue())
        self.assertIn('G>D / D>G', buf.getvalue())

    def test_paired_interval_uses_question_totals(self):
        col = tuple((i % 5 - 2) * ee.UNIT // 2 for i in range(24))
        rng = Random(47024)
        resampled = sorted(sum(rng.choices(col, k=24)) / ee.UNIT for _ in range(10_000))
        self.assertEqual(ee._bootstrap()(col), [resampled[249], resampled[9749]])


if __name__ == '__main__':
    unittest.main()
