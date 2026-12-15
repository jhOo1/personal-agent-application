"""Check the distribution by brute force on a toy panel and its mean by task marginals."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb
import unittest

import allocation_results as a


class Budget(unittest.TestCase):
    def test_repeated_draws_are_scored_jointly(self):
        # First task needs both of its two possible sources withheld.
        # The second task needs its source shown.
        options = [Counter({(0,0):1,(1,1):2,(2,1):1}),Counter({(0,2):1,(1,0):1})]
        for quota in range(4):
            expected = Counter(int(0 in keep or 1 in keep)+2*int(2 not in keep)
                               for keep in combinations(range(3),quota))
            self.assertEqual(expected,a.counts(options,quota))

    def test_per_task_expectations(self):
        files = a.load("allocation_inputs")
        saved = a.load("allocation_stats")
        self.assertEqual(a.report(files),saved)
        t,draft,active,ratings = a.setup(files)
        for judge,r in ratings.items():
            for mode, result in saved[judge].items():
                parts = a.tasks(t,draft,active,r,files["added"],mode)
                total = Fraction(0)
                for part in parts.values():
                    n,q = part["total"],part["quota"]
                    for freq in part["terms"]:
                        m = max(k for k,_ in freq)
                        # For each local subset, the rest of the quota is filled elsewhere.
                        for (k,g),count in freq.items():
                            if 0<=q-k<=n-m:
                                total += Fraction(count*g*comb(n-m,q-k),comb(n,q))
                self.assertEqual(round(float(total/6),5),result["advantage_pp"])
                self.assertEqual(sum(map(int,result["counts_in_sixths"].values())),
                                 int(result["allocations"]))

    def test_original_inputs_required(self):
        inputs = a.load("allocation_inputs")
        inputs["added"].popitem()
        with self.assertRaises(ValueError):
            a.report(inputs)
