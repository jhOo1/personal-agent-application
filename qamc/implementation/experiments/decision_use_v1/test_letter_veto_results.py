"""Checks independent of the API and letter text."""
import unittest

from letter_veto_results import load, report, validate, qualifies


class TestVetoLedger(unittest.TestCase):
    def test_recovery(self):
        d = load("letter_veto")
        stats = report(d)
        self.assertEqual(stats, load("letter_veto_stats"))
        self.assertEqual(stats["either_passes"], 8)
        self.assertEqual(stats["different_choices"], 3)
        self.assertEqual(stats["paired"]["task_vs_style"]["losses"], 1)
        self.assertFalse(qualifies(stats))

    def test_drop_or_change(self):
        for case in ("id","draft","vote","choice"):
            with self.subTest(case=case):
                d = load("letter_veto")
                key = next(iter(d["rows"]))
                r = d["rows"][key]
                if case == "id":
                    del d["rows"][key]
                if case == "draft":
                    r["answers"]["short"] = "0"*64
                if case == "vote":
                    r["votes"]["style"].pop()
                if case == "choice":
                    r["selected"]["task"] = "other"
                with self.assertRaises(ValueError):
                    validate(d)

    def test_advancement_requires_more_than_joint(self):
        stats = load("letter_veto_stats")
        target = stats["scores"]["task"]
        target["passed"] = 6
        self.assertTrue(qualifies(stats))
        target["full"] = 11
        self.assertFalse(qualifies(stats))
