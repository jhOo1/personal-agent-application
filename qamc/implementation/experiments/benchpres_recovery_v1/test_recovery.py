"""Offline regression tests for assignment identity and paired grading."""
import copy
import json
from pathlib import Path
import unittest

import factorial
from inspect_results import check

BASE = Path(__file__).resolve().parent


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((BASE / "results.json").read_bytes())
        cls.grid = json.loads((BASE / "factorial.json").read_bytes())

    def test_early_success_cannot_be_replaced(self):
        data = copy.deepcopy(self.data)
        cells = data["delivered"]["rounds"][0][0].split()
        cells[0] = cells[0][:2] + ("p" if cells[0][-1] == "f" else "f")
        data["delivered"]["rounds"][0][0] = " ".join(cells)
        with self.assertRaisesRegex(ValueError, "Original delivery changed"):
            check(data)

    def test_draft_edit_roster(self):
        data = copy.deepcopy(self.data)
        data["changed_draft_to_delivery"]["wp"] -= 1
        with self.assertRaisesRegex(ValueError, "Draft transition counts"):
            check(data)

    def test_retained_flag_binding(self):
        grid = copy.deepcopy(self.grid)
        cells = grid[0][0].split()
        ix = next(i for i, t in enumerate(cells[:4]) if not t.endswith("."))
        cells[ix] = cells[ix][:-1] + str(1-int(cells[ix][-1]))
        grid[0][0] = " ".join(cells)
        with self.assertRaisesRegex(ValueError, "Incorrect attribute binding"):
            factorial.summarize(grid, self.data)

    def test_missing_cell(self):
        grid = copy.deepcopy(self.grid)
        grid[-1][-1] = " ".join(grid[-1][-1].split()[:-1])
        with self.assertRaises(ValueError):
            factorial.summarize(grid, self.data)

    def test_score_field(self):
        token = "11040151"
        self.assertEqual(factorial.encode(factorial.decode("11041151")), "11041151")
        with self.assertRaisesRegex(ValueError, "preference counts"):
            factorial.decode(token)
        with self.assertRaisesRegex(ValueError, "Bad Joint"):
            factorial.decode("11041150")

    def test_full_grid(self):
        output = factorial.summarize(self.grid, self.data)
        direct = output["direct"]
        self.assertEqual(direct["rows"]["full_draft"]["joint"], 183)
        self.assertEqual(direct["rows"]["selected_draft"]["joint"], 309)
        self.assertEqual(direct["rows"]["selected_delivery"]["joint"], 336)
        self.assertEqual(direct["paired"]["by_profile"], [12,27,27,60])
        self.assertEqual(direct["retained_all"]["paired"], {"01":90,"10":35,"11":520,"00":57})
        self.assertEqual(direct["retained_O"]["paired"], {"01":37,"10":20,"11":263,"00":31})
        self.assertEqual(output["all"]["rows"]["selected_delivery"]["joint"], 631)


if __name__ == "__main__":
    unittest.main()
