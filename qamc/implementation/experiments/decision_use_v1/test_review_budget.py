from collections import Counter
from fractions import Fraction
from itertools import combinations
import unittest

import review_budget_results as rb


class ReviewTest(unittest.TestCase):
    def test_combinatorics_against_all_subsets(self):
        ts = {0:rb.TRACKS[0], 1:rb.TRACKS[1], 2:rb.TRACKS[2]}
        draft = {0:[1, 1, 1], 1:[4, 4, 1], 2:[3]}
        scores = {"0-0":3, "0-1":1, "1-0":2, "1-1":1, "1-2":2}
        rows = {k:dict(score=v) for k,v in scores.items()}
        for yes in (set(), set(scores), {"0-1","1-1"}):
            for quota in range(6):
                avg, cells, n, k = rb.panel(ts, draft, rows, yes, quota)
                selected = [set(s) for s in combinations(scores, quota)
                            if len(set(s) & yes) == min(quota, len(yes))]
                for weights in ({0:1,1:1,2:2}, {0:0,1:1,2:0}):
                    outcomes = Counter()
                    for edits in selected:
                        local = {i:list(v) for i,v in draft.items()}
                        for key in edits:
                            i,j = map(int,key.split("-"))
                            local[i][j] = scores[key]
                        outcomes[sum(weights[i]*rb.passed(ts[i], local[i]) for i in ts)] += 1
                    self.assertEqual(rb.exact(cells, weights, n, k), outcomes)
                    self.assertEqual(sum(weights[i]*avg[i] for i in ts),
                                     Fraction(sum(s*m for s,m in outcomes.items()), len(selected)))

    def test_both_failures_must_be_fixed(self):
        cell = rb.task_options(rb.TRACKS[1], [3,5,2], {0:1,1:1}, [0,1])
        self.assertEqual(rb.expected(cell, 2, 3, 2), Fraction(1,3))

    def test_private_consistency(self):
        data = rb.load("review_budget")
        out = rb.report(data, False)
        self.assertEqual(out["policies"]["private"]["matched"]["passes"], [200,186,98])
        self.assertEqual(out["no_review"]["passes"], [200,179,98])
        first = next(r for r in data["rows"].values() if r["reuse"])
        first["score"] = 1 + first["score"] % 5
        with self.assertRaises(ValueError):
            rb.validate(data)

    def test_invalid_trial(self):
        with self.assertRaises(ValueError):
            rb.partition({"1"}, {"0"}, 1)
        with self.assertRaises(ValueError):
            rb.partition({"1"}, {"1"}, 2)
