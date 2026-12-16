"""Offline tests of the prospective within-question calculation."""
from itertools import combinations,product
import unittest
from statistics import mean
from study.replay_fresh import expected,interval,similarity


class AllocationTest(unittest.TestCase):
    def test_break_ties_by_enumeration(self):
        keys=range(5)
        gains=[1,0,-1,-1,1]
        for priorities in product(range(3),repeat=5):
            for k in range(6):
                choices=list(combinations(keys,k))
                top=max(sum(priorities[i] for i in c) for c in choices)
                avg=mean(sum(gains[i] for i in c) for c in choices if sum(priorities[i] for i in c)==top)
                self.assertAlmostEqual(expected(keys,k,priorities,gains),avg)

    def test_paired_clusters(self):
        self.assertEqual(interval([0]*36),dict(change=0,ci=[0,0]))
        self.assertEqual(interval([1]*36),dict(change=16.66667,ci=[16.66667]*2))
        self.assertEqual(interval([0]*35+[1])["change"],round(100/216,5))

    def test_similarity(self):
        self.assertEqual(similarity("周末读书","读书"),similarity("读书","周末读书"))
        self.assertAlmostEqual(float(similarity("周末读书","读书")),1/3)
        self.assertEqual(similarity("选书架","书笔"),0)


if __name__=="__main__":
    unittest.main()
