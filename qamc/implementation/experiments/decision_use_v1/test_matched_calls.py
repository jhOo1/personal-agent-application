from copy import deepcopy
from itertools import product
import unittest

import matched_calls as m


class FixedBudget(unittest.TestCase):
    def test_counts_choices_with_equal_cost(self):
        def item(order, calls, writes, outcome):
            return dict(order=order, read=calls, write=writes, scores={
                "first": {"Macro": int(outcome > 0)}, "v41": {"Macro": int(outcome < 0)}})

        rows = {0: [item("BCA", 4, 1, 1), item("BAC", 3, 0, 0), item("BAC", 4, 1, 1)],
                1: [item("BCA", 4, 1, -1), item("BAC", 5, 1, 1)]}
        dist = m.allocate(rows)
        self.assertEqual(dist, m.Counter(m.total(x) for x in product(*rows.values())))
        self.assertEqual(dist[10, 2, 0], 2)
        self.assertEqual(sum(dist.values()), 6)

    def test_zero_budget_for_a_question(self):
        self.assertEqual(m.allocate({0: [{"order": "BAC"}]}), {(0, 0, 0): 1})

    def test_changed_reader_counts(self):
        data = deepcopy(m.load("matched_calls"))
        k = next(k for k, v in data["calls"].items() if v[1] > 0)
        data["calls"][k][1] = 0
        with self.assertRaises(ValueError):
            m.report(data)
