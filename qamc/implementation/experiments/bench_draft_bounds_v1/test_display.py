"""Check the two roles for edits, paired denominators and manuscript contrasts."""
import unittest
from unittest.mock import patch

import analyze
import display
from test_drafts import ledger


def fixture():
    data = ledger(3)
    row = "Pff wfp pFF fxp " + "fpf " * 6 + "vvvv"
    data["rounds"] = [[row] * 39 for _ in range(3)]
    report = {"open_rounds": [], "rounds": {}}
    for k in range(1, 4):
        report["rounds"][str(k)] = {
            "paired": 351,
            "methods": {
                "QAMC": {"valid": 390, "totals": {"joint": 78}},
                "DES2GEN": {"valid": 351, "totals": {"joint": 234}},
                "SELECTIVITY": {"valid": 390, "totals": {"joint": 39}},
            }}
    return data, report


class TestDisplay(unittest.TestCase):
    def test_incomplete(self):
        with self.assertRaisesRegex(ValueError, 'three'):
            display.summary(ledger())

    def test_edit_is_unknown_only_for_draft(self):
        data, report = fixture()
        full = display.check_settlement(data, report)
        self.assertEqual(full["Joint"]["all"]["methods"]["QAMC"]["draft"], [117, 234])
        self.assertEqual(full["waive-bold"]["all"]["methods"]["QAMC"]["draft"], [234, 351])
        self.assertEqual(full["Joint"]["compiled"]["assigned"], 468)
        self.assertEqual(full["Joint"]["delegated"]["assigned"], 702)
        figure = display.table(full)
        self.assertEqual(figure.count(r"\nativebar"), 6)
        self.assertEqual(figure.count(r"\waivebar"), 6)
        # Direct drafts per quartet give Q=1..2, D=0..2, S=2..3.
        self.assertIn("[-25.0,50.0]", figure)
        self.assertIn("[-50.0,0.0]", figure)
        self.assertNotIn("-0.0,", figure)
        self.assertEqual(display.signed(-0.001), "0.0")

    @patch.object(analyze, "percentile_envelope", return_value=[-50, 50])
    def test_require_independent_agreement(self, _):
        data, report = fixture()
        report["rounds"]["2"]["paired"] -= 1
        with self.assertRaisesRegex(ValueError, "Matched count"):
            display.check_settlement(data, report)
        data, report = fixture()
        report["rounds"]["1"]["methods"]["QAMC"]["totals"]["joint"] -= 1
        with self.assertRaisesRegex(ValueError, "successes"):
            display.check_settlement(data, report)
        data, report = fixture()
        report["rounds"]["3"]["methods"]["DES2GEN"]["valid"] += 1
        with self.assertRaisesRegex(ValueError, "Coverage"):
            display.check_settlement(data, report)


if __name__ == "__main__":
    unittest.main()
