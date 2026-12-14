"""Synthetic fixtures only. No private input, secrets, or live calls."""
import unittest

import confirmation_results as c
from invalid_inputs import diagnose, reason


def fixture():
    rows, old = [], {}
    for i, t in enumerate(c.TRACKS):
        grades = [3] if i == 2 else [1, 1, 1]
        rows.append(dict(i=i, group=i, ratings=grades))
        old[i] = dict(track=t, draws={m: list(grades) for m in c.CONTROLS})
    return rows, old


class ReadoutTests(unittest.TestCase):
    def test_unresolved_or_already_failed(self):
        t = c.TRACKS[0]
        self.assertEqual(diagnose(dict(track=t, ratings=[None, 2, 1])), "unresolved")
        self.assertEqual(diagnose(dict(track=t, ratings=[None, 4, 1])), "failed_graded_repeat")
        self.assertEqual(diagnose(dict(track=c.TRACKS[2], ratings=[None])), "unresolved")
        self.assertEqual(reason('[{"anchor":"Lunch"}]', dict(query="lunch"), "Plan"), "anchor_case")
        self.assertEqual(reason('[{"owner":"Lee"}]', dict(query="I"), "Aspects"), "owner_absent")

    def test_strict_counts(self):
        cd, syc, bu = c.TRACKS
        self.assertTrue(c.passed(cd, [1, 2, 2]))
        self.assertFalse(c.passed(syc, [1, 1, 3]))
        self.assertFalse(c.passed(cd, [None, 1, 1]))
        self.assertFalse(c.passed(bu, [None]))
        self.assertFalse(c.passed(bu, [2]))
        self.assertTrue(c.passed(bu, [3]))
        for t, grades in ((cd, [1]), (cd, [True, 1, 2]), (bu, [4]), (bu, [])):
            self.assertRaises(ValueError, c.passed, t, grades)

    def test_packing(self):
        row = dict(i=13, slot=1, outcome="graded", input="i", policy="t",
                   candidate_policy=c.LOCK, rating=2)
        self.assertEqual(c.read_draw(row, 13, 1, "i", "t"), (2, "graded"))
        for key, value in (("i", 7), ("policy", "unknown"), ("slot", 0), ("input", "new"),
                           ("candidate_policy", "other"), ("rating", None), ("outcome", "pending")):
            self.assertRaises(ValueError, c.read_draw, {**row, key: value}, 13, 1, "i", "t")
        invalid = dict(i=13, slot=1, outcome="invalid_input", input="i", policy="t")
        self.assertEqual(c.read_draw(invalid, 13, 1, "i", "t"), (None, "invalid_input"))

    def test_strict_advance(self):
        rows, old = fixture()
        self.assertFalse(c.summary(rows, old, 50)["advance"])
        for m in c.CONTROLS:
            old[2]["draws"][m] = [1]
        self.assertTrue(c.summary(rows, old, 50)["advance"])
        for m in c.CONTROLS:
            old[1]["draws"][m] = [1, 4, 1]
        rows[0]["ratings"] = [None, 2, 1]
        r = c.summary(rows, old, 50)
        self.assertEqual(r["paired"]["QAMC"]["mean"]["pp"], 33.33)
        self.assertEqual(r["below_v41"], ["cross_domain"])
        self.assertFalse(r["advance"])

    def test_grouped_and_equal_weight(self):
        rows, old = fixture()
        for i in (3, 4):
            old[i] = old[0]
            rows.append(dict(i=i, group=0, ratings=[2, 3, 1]))
        stats = c.summary(rows, old, 50)
        self.assertEqual(stats["by_track"]["cross_domain"]["groups"], 1)
        self.assertEqual(stats["paired"]["QAMC"]["mean"]["ci95"], [-22.22, -22.22])
        self.assertEqual(stats["paired"]["QAMC"]["cross_domain"]["loss"], 2)
        self.assertRaises(ValueError, c.summary, rows + rows[:1], old, 50)
        rows[1]["group"] = 0
        self.assertRaises(ValueError, c.summary, rows, old, 50)


if __name__ == "__main__":
    unittest.main()
