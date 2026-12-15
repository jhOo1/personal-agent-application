"""Check the veto using the archived writing assignments and their paired ratings."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import veto_results as v


class SelectedCommission(unittest.TestCase):
    def test_switch(self):
        reference = v.load("commission")
        tracks, _, panel, active = v.panels(reference)
        gate, ratings = v.selected({}, "old", v.MAIN, reference["rows"])
        comparisons = v.evaluate(tracks, panel["previous"], active, gate, ratings, True)
        self.assertEqual(sum(gate.values()), 30)
        self.assertEqual(comparisons["tasks"]["veto"], [6, 3, 6])
        self.assertEqual(comparisons["actual"]["passes"], [200, 179, 93])
        self.assertNotIn(474, comparisons["actual"]["gains"])
        for k, row in reference["rows"].items():
            key = "assigned" if row["edges"]["assigned"] == 0 else "repeat"
            self.assertEqual(ratings[k]["veto"], row["scores"][key])

    def test_omit_one_grader(self):
        with self.assertRaises(ValueError):
            v.report(dict(version=v.LOCK, rows=v.load("commission")["rows"], other={}))

    def test_first_wave_separation(self):
        ref = v.load("commission")
        tracks, _, panel, active = v.panels(ref)
        gate, ratings = v.selected({}, "old", v.MAIN, ref["rows"])
        result = v.evaluate(tracks, panel["previous"], active, gate, ratings, False)
        self.assertNotIn("actual", result)
        self.assertEqual(result["relative_to"]["repeat"]["difference"], [0, 3, 0])


if __name__ == "__main__":
    unittest.main()
