"""Unit and exhaustive invariants for the structured, deterministic probe."""
from collections import Counter
from itertools import combinations, permutations
import unittest

import probe as p


def pools(memory, items, diverse=True):
    return p.run_user(memory, lambda first, key: p.top_one(items, first, key, diverse))


class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = p.evaluate()
        cls.next = p.evaluate(False)

    def test_equal_retrieval_budget_and_observable_channels(self):
        for mode in (True, False):
            for _, items, a, b, _, _ in p.fixtures():
                for memory in (a, b):
                    calls = []

                    def lookup(previous, predicate):
                        calls.append((previous, predicate))
                        return p.top_one(items, previous, predicate, mode)

                    blind, guided = p.run_user(memory, lookup)
                    first = min(items, key=lambda x: x.price)
                    self.assertEqual(calls[:3], [(None, None), (first, None), (None, None)])
                    self.assertEqual(len(calls), 4)
                    self.assertEqual(calls[3][0], first)
                    self.assertEqual(len(blind), len(guided))
                    self.assertEqual(len(set(blind)), 2)
                    self.assertIn(first, blind)
                    self.assertIn(first, guided)
                    self.assertEqual(blind, tuple(sorted(blind)))
                    self.assertEqual(guided, tuple(sorted(guided)))
                    if memory.context != 'work':
                        self.assertEqual(blind, guided)
                        self.assertIsNone(calls[-1][1])

    def test_no_free_third_lookup_on_miss(self):
        calls = []

        def lookup(previous, predicate):
            calls.append(predicate)
            return p.top_one(p.catalog(), previous, predicate)

        hit = p.search(p.Memory('work', 'unknown'), lookup)
        self.assertEqual(len(hit), 1)
        self.assertEqual(calls, [None, ('site', 'unknown')])

    def test_blind_choice_and_price_priority(self):
        for sale in ('', 'upper', 'lower'):
            for pair in combinations(p.catalog(sale), 2):
                for order in permutations(pair):
                    self.assertEqual(p.choose(pair, p.EMPTY, order), min(order, key=lambda x:x.price))
                    for site in p.SITES:
                        for shelf in p.SHELVES:
                            if any(x.site == site for x in pair):
                                record = p.Memory('work', site, shelf)
                                self.assertIn(p.choose(pair, record, order),
                                              p.acceptable(pair, site, shelf))

    def test_one_order_two_different_meanings_of_same_output(self):
        items = p.catalog()
        a = p.Memory('work', 'west')
        b = p.Memory('work', 'west', 'lower')
        y = p.decisions(pools(a, items), a, items)
        z = p.decisions(pools(b, items), b, items)
        self.assertNotIn(y['01'], p.acceptable(items, 'west'))
        self.assertEqual(y['11'], z['11'])
        self.assertIn(z['11'], p.acceptable(items, 'west', 'lower'))
        # Keep the task and A fixed. With an opposing preference B now loses.
        c = p.Memory('work', 'west', 'upper')
        w = p.decisions(pools(c, items), c, items)
        self.assertEqual(w['11'], y['11'])
        self.assertNotIn(w['11'], p.acceptable(items, 'west', 'upper'))

    def test_compatible_does_not_require_identical_outputs(self):
        items = p.catalog()
        a = p.Memory('work', 'west')
        b = p.Memory('holiday', 'west')
        y = p.decisions(pools(a, items), a, items)
        z = p.decisions(pools(b, items), b, items)
        self.assertNotIn(y['01'], p.acceptable(items, 'west'))
        self.assertIn(y['11'], p.acceptable(items, 'west'))
        self.assertTrue({y['01'], y['11']} <= p.acceptable(items))
        self.assertNotEqual(y['11'], z['11'])

    def test_reduced_tie_order_integration_matches_full_enumeration(self):
        items = p.catalog()
        ma = p.Memory('work', 'west', 'lower')
        mb = p.Memory('work', 'north', 'lower')
        good_a = p.acceptable(items, 'west', 'lower')
        good_b = p.acceptable(items, 'north', 'lower')
        pa, pb = pools(ma, items, False), pools(mb, items, False)
        compressed = p.outcomes(ma, mb, good_a, good_b, pa, pb)
        direct = Counter()
        for priority in permutations(items):
            y = p.decisions(pa, ma, priority)
            z = p.decisions(pb, mb, priority)
            for k in p.CELLS:
                direct['a_'+k] += y[k] in good_a
                direct['b_'+k] += z[k] in good_b
                direct['same_'+k] += y[k] == z[k]
                direct['both_'+k] += y[k] in good_a and z[k] in good_b
        for k, v in direct.items():
            self.assertEqual(v, compressed[k])

    def test_factorial_invariants(self):
        for report in (self.main, self.next):
            for row in report.values():
                self.assertEqual(row['n'], 6 * 720**2)
                self.assertEqual(row['a_11'] - row['a_01'], row['gain'] - row['loss'])
                self.assertEqual(row['pool_1'] - row['pool_0'], row['pool_gain'] - row['pool_loss'])
                self.assertLessEqual(row['same_both_gain'], row['same_gain'])
                for k in p.CELLS:
                    self.assertLessEqual(row['a_'+k], row['pool_'+k[0]])
            null = report['irrelevant']
            self.assertEqual(null['same_11'], null['n'])
            self.assertEqual(null['gain'] + null['loss'], 0)
            self.assertGreater(report['stale_site']['loss'], report['stale_site']['gain'])
            self.assertEqual(report['price_first']['both_11'], report['price_first']['n'])

    def test_control_bounds(self):
        n = self.main['compatible']['n']
        row = self.main['compatible']
        # Two results cover at most two of the three equiprobable sites.
        self.assertEqual(3 * row['a_01'], 2 * n)
        self.assertEqual(5 * self.next['compatible']['a_01'], 3 * n)
        self.assertEqual(3 * row['compatible_gain'], n)
        self.assertEqual(row['new_optimum'], row['gain'])
        self.assertEqual(row['same_gain'], 0)
        self.assertEqual(6 * self.main['shared_need']['same_both_gain'], n)
        self.assertEqual(self.main['opposed_ties']['both_11'], 0)
        self.assertEqual(self.main['opposed_ties']['same_11'], n)


if __name__ == '__main__':
    unittest.main()
