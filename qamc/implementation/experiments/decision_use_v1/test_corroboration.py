from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import corroboration as policy


class Corroboration(unittest.TestCase):
    def setUp(self):
        self.view = dict(decisions=[
            dict(index=0, kind="personal", evidence=[]),
            dict(index=1, kind="personal", evidence=[dict(source="p")])
        ])
        self.proposals = [dict(id=k, d=0, kind="situation") for k in ("x", "y", "z")]
        self.records = [dict(memory_id=k, text=k) for k in "pxyztu"]

    def test_one_id_repeated(self):
        review = {"x": (0, "situation")}
        groups = policy.partition(self.view, self.proposals*3, review)
        self.assertEqual(groups["single"], {"x"})
        self.assertFalse(groups["combined"])

    def test_changed_destination_or_role(self):
        review = {"x": (0, "situation"), "y": (1, "situation"), "z": (0, "constraint")}
        groups = policy.partition(self.view, self.proposals, review)
        self.assertEqual(groups["single"], {"x"})
        self.assertFalse(groups["combined"])

    def test_disjoint_uses(self):
        review = {"x": (0, "situation"), "y": (0, "situation"),
                  "t": (0, "preference"), "u": (1, "preference")}
        parts = policy.partition(self.view, self.proposals, review)
        self.assertEqual(parts["complete"], {"u"})
        self.assertEqual(parts["corroborate"], {"x", "y"})
        after = policy.project(self.view, self.records, self.proposals, review)
        self.assertEqual(policy.links.visible(after), {"p", "x", "y", "u"})
        self.assertEqual(policy.links.visible(self.view), {"p"})


if __name__ == "__main__":
    unittest.main()
