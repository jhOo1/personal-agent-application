"""Exercise the paired readout without using the new answers."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import role_edit_results as regrade


def fixture():
    t, _, draft, facts, _, active = regrade.select(regrade.load("router_audit"))
    rows = {}
    for k, path in active.items():
        i, j = map(int, k.split("-"))
        names = ("draft", *regrade.ARMS[path])
        n = 3 if path == "check" else 2 + int(bool(facts[k]["info"]["extra"]))
        rows[k] = dict(path=path, unique=n, groups=dict.fromkeys(names, 0),
                       scores=dict.fromkeys(names, draft[i][j]))
    return dict(version=regrade.LOCK, rows=rows)


class PairedEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zero = fixture()

    def test_no_changes(self):
        r = regrade.report(self.zero, False)
        self.assertEqual(len(r["counts"]), 10)
        self.assertEqual(r["distinct_new_answers"], 0)
        self.assertTrue(all(c["passes"] == [200, 179, 93] for c in r["counts"].values()))
        self.assertEqual(r["external_margins"], [0, 3, -4])
        self.assertEqual(r["tasks"], dict(check=65, personal=25))

    def test_all_siblings(self):
        data = deepcopy(self.zero)
        k = next(k for k, r in data["rows"].items() if r["path"] == "check" and int(k[:3]) < 200)
        row = data["rows"][k]
        row["scores"]["focused"] = 3
        row["groups"]["focused"] = 1
        r = regrade.report(data, False)
        self.assertEqual(r["comparisons"]["retention"]["lost"], [int(k[:3])])
        self.assertEqual(r["comparisons"]["focus"]["mean"], -0.1667)
        self.assertEqual(r["ablations"]["personal"]["losses"], 0)
        self.assertEqual(r["ablations"]["check"]["losses"], 1)
        self.assertEqual(r["comparisons"]["instruct"]["mean"], 0)

    def test_added_record(self):
        data = deepcopy(self.zero)
        k = next(k for k, r in data["rows"].items() if int(k[:3]) >= 400 and
                 r["unique"] == 3 and r["scores"]["draft"] < 3)
        row = data["rows"][k]
        for arm in ("flat", "bound"):
            row["groups"][arm] = 1
            row["scores"][arm] = 3
        r = regrade.report(data, False)
        self.assertEqual(r["comparisons"]["restore"]["gained"], [int(k[:3])])
        self.assertEqual(r["distinct_new_answers"], 1)
        self.assertEqual(r["ablations"]["personal"]["passes"], [200, 179, 94])
        self.assertEqual(r["ablations"]["check"]["passes"], [200, 179, 93])
        self.assertEqual(r["comparisons"]["generic"]["mean"], 0.3333)
        self.assertEqual(r["comparisons"]["expose"]["mean"], 0)

    def test_ledger_damage(self):
        for case in ("missing", "extra", "alias", "wrong_grade", "renumber", "path", "null"):
            with self.subTest(case=case), self.assertRaises(ValueError):
                data = deepcopy(self.zero)
                row = next(r for r in data["rows"].values() if r["unique"] == 2)
                if case == "missing":
                    data["rows"].popitem()
                elif case == "extra":
                    row["scores"]["more"] = 1
                elif case == "alias":
                    row["groups"]["flat"] = 1
                elif case == "wrong_grade":
                    row["scores"]["bound"] = row["scores"]["draft"] % 3 + 1
                elif case == "renumber":
                    row["groups"]["bound"] = 2
                elif case == "path":
                    row["path"] = "check"
                else:
                    row["scores"]["bound"] = None
                regrade.report(data, False)


if __name__ == "__main__":
    unittest.main()
