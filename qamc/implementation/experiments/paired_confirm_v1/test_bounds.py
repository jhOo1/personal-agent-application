"""Synthetic checks only. Run python -B -m unittest -v test_bounds."""

from copy import deepcopy
from itertools import product
from random import Random
import unittest

if __package__:
    from . import bounds
else:
    import bounds


def score(a, b):
    return [[a, b], [a, b]]


def case(*scores, **options):
    slots = {k: [None, None] for k in bounds.benefit.ARMS}
    slots.update(empty=[0])
    slots.update(options)
    return dict(slots=slots, scores=list(scores))


def panel(*rows):
    return list(rows) + [case(score(0, 0)) for _ in range(24 - len(rows))]


def brute_force(row):
    """Direct Cartesian completion without factoring by text or using benefit."""
    cells = deepcopy(row['scores'])
    slots = row['slots']
    empty = slots['empty'][0]
    holes = [(t, j, i) for t, text in enumerate(cells) for j, pair in enumerate(text)
             for i, v in enumerate(pair) if v is None]

    def passes(t):
        if empty is None or t is None:
            return False
        return any(all(cells[t][j][h] > cells[empty][j][h] and
                       cells[t][j][1-h] >= cells[empty][j][1-h] for j in (0, 1))
                   for h in (0, 1))

    out = set()
    for values in product(range(3), repeat=len(holes)):
        for (t, j, i), v in zip(holes, values):
            cells[t][j][i] = v
        out.add(tuple(int(any(map(passes, slots[a]))) for a in bounds.ARMS))
    return out


class Bounds(unittest.TestCase):
    def test_shared_reference_and_aliased_slots(self):
        # The reference is filled once. An identical competitor in two arms
        # cannot help one but fail the other even if its grades are missing.
        a = case(score(None, 0), score(1, 0), score(1, 0),
                 compiled=[1, 1], full=[0, None], repeat=[2, 0])
        b = case(score(0, 1), score(None, None),
                 compiled=[1, 1], full=[1, 1], repeat=[1, None])
        data = panel(a, b)
        old = deepcopy(data)
        out = bounds.summarize(data)
        self.assertEqual(data, old)
        self.assertEqual(out['missing_grades'], [3, 3])
        self.assertEqual(out['arms'], dict(compiled=[0, 2], full=[0, 1], repeat=[0, 2]))
        self.assertEqual(out['compiled_vs_repeat'], dict(delta=[0, 0], p=[1, 1]))
        self.assertEqual(out['full_vs_repeat']['delta'], [-1, 0])
        self.assertEqual(out['variable_questions'], 2)

    def test_missing_delivery_and_only_baseline(self):
        a = case(score(None, None), score(2, 2), empty=[None], full=[1, 1])
        b = case(score(None, None), compiled=[0, 0], repeat=[None, 0])
        out = bounds.summarize(panel(a, b, case(empty=[None])))
        self.assertEqual(out['missing_empty'], 2)
        self.assertEqual(out['variable_questions'], 0)
        self.assertTrue(all(v == [0, 0] for v in out['arms'].values()))

    def test_complete_panel_and_discordance(self):
        win = case(score(0, 0), score(2, 0), compiled=[1, 1], full=[0, 1])
        loss = case(score(0, 0), score(0, 2), repeat=[1, None])
        rows = panel(*[win] * 7, loss)
        fixed = bounds.summarize(rows)
        main = bounds.benefit.summarize(rows)['compiled_vs_repeat']
        self.assertEqual(fixed['compiled_vs_repeat']['delta'], [main['delta']] * 2)
        self.assertEqual(fixed['compiled_vs_repeat']['p'], [main['p']] * 2)
        self.assertEqual(fixed['full_vs_repeat']['p'], [18/256] * 2)
        # Two optional repeat wins can offset two fixed compiled wins.
        variable = case(score(0, 0), score(None, 0), repeat=[1, None])
        result = bounds.summarize(panel(win, win, variable, variable))
        self.assertEqual(result['compiled_vs_repeat'], dict(delta=[0, 2], p=[0.5, 1]))

    def test_cartesian_cross_check(self):
        rng = Random(47024)
        for _ in range(100):
            cells = [score(rng.randrange(3), rng.randrange(3)) for _ in range(4)]
            for pos in rng.sample(range(16), rng.randrange(6)):
                cells[pos // 4][pos // 2 % 2][pos % 2] = None
            assignments = {k: rng.choices([None, 0, 1, 2, 3], k=2) for k in bounds.ARMS}
            row = case(*cells, **assignments)
            self.assertEqual(bounds._question(row), brute_force(row))

    def test_all_missing_and_invalid_inputs(self):
        # This is 3**28 cell assignments, but only eight joint pass patterns.
        row = case(*[score(None, None) for _ in range(7)], compiled=[1, 2],
                   full=[3, 4], repeat=[5, 6])
        self.assertEqual(bounds._question(row), set(product((0, 1), repeat=3)))
        for bad in ([], panel({}), panel(case(score(0, 3))),
                    panel(case(score(1, 0), full=[0, -1]))):
            with self.assertRaises(ValueError):
                bounds.summarize(bad)


if __name__ == '__main__':
    unittest.main()
