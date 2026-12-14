from collections import Counter
from itertools import combinations
import unittest

import priority_check as pc


class PriorityChecks(unittest.TestCase):
    def test_distribution_against_explicit_enumeration(self):
        for observations in ([], [1, 1, 0, -1], [-1, -1, 0, 0, 1], [0, 0, 0]):
            for k in range(len(observations)+1):
                expected = Counter(sum(xs) for xs in combinations(observations, k))
                self.assertEqual(pc.distribution(Counter(observations), k), expected)

    def test_quota_convolution(self):
        a, b = [-1, 0, 1, 1], [0, 0, 1, -1, -1]
        expected = Counter(sum(x)+sum(y) for x in combinations(a, 2) for y in combinations(b, 3))
        self.assertEqual(pc.combine(pc.distribution(Counter(a), 2),
                                    pc.distribution(Counter(b), 3)), expected)

    def test_wrong_role_margin(self):
        data = pc.load("priority_check")
        pc.verify(data)
        data["roles"]["implicit_BCA"]["dominate"]["n"] += 1
        with self.assertRaises(ValueError):
            pc.verify(data)

    def test_quota_drift(self):
        data = pc.load("priority_check")
        data["controls"]["read"]["quotas"]["explicit"]["selected"] += 1
        with self.assertRaises(ValueError):
            pc.verify(data)
