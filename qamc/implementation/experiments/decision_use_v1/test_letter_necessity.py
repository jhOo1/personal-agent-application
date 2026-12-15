import unittest

import letter_necessity_results as analysis
from support_results import load


class Necessity(unittest.TestCase):
    def test_no_grade_selection_after_incomplete_coverage(self):
        data=load("necessity_pilot")
        data["rows"].pop(next(iter(data["rows"])))
        with self.assertRaisesRegex(ValueError,"Missing author"):
            analysis.report(data)

    def test_draft_agreement(self):
        data=load("necessity_pilot")
        self.assertEqual(analysis.report(data),load("necessity_pilot_stats"))
        item=next(iter(data["rows"].values()))
        item["scores"]["short"]["brief"] ^= 1
        with self.assertRaisesRegex(ValueError,"Inconsistent attribute"):
            analysis.report(data)

    def test_pilot_rule(self):
        metrics=dict(passed=3,full=12,misused=0)
        scores={"incumbent":metrics, "short":dict(metrics,passed=6,full=11),
                "purpose":dict(metrics,passed=10,full=10)}
        self.assertEqual(analysis.nominate(scores),"short")
        scores["short"]["misused"]=1
        self.assertIsNone(analysis.nominate(scores))
        scores["purpose"]["full"]=11
        self.assertEqual(analysis.nominate(scores),"purpose")
        scores["short"]=dict(scores["purpose"])
        self.assertEqual(analysis.nominate(scores),"short")
