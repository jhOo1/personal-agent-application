"""Offline checks on synthetic requests. No access to benchmark labels."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import decision_use as p


class DecisionUseTest(unittest.TestCase):
    def setUp(self):
        self.task = {"query": "Recommend a laptop for me. Which lasts longest within budget?"}
        self.plan = p.plan(self.task, json.dumps([
            {"kind": "choice", "anchor": "Recommend a laptop for me"},
            {"kind": "independent", "anchor": "Which lasts longest within budget?"}]))
        self.source = [{"memory_id": "M3", "text": "My preferred laptop is A."}]
        self.links = [dict(id="M3", d=d, kind="preference", quote=self.source[0]["text"])
                      for d in (0, 1)]

    def test_same_preference_two_decisions(self):
        linked, invalid = p.links(self.source, self.plan, json.dumps(self.links))
        self.assertEqual(invalid, 0)
        a, b = [p.project(self.task, self.plan, linked, {"M3"}, protect=guard)["decisions"]
                for guard in (False, True)]
        self.assertEqual(a[0], b[0])
        self.assertTrue(b[0]["evidence"])
        self.assertTrue(a[1]["evidence"])
        self.assertFalse(b[1]["evidence"])
        self.assertEqual(len(b), 2)

    def test_invalid_link_does_not_erase_a_valid_constraint(self):
        links = [dict(self.links[0], kind="constraint"), dict(self.links[1], quote="invented"),
                 dict(self.links[0], id="M9"), dict(self.links[0], d=True)]
        good, bad = p.links(self.source, self.plan, json.dumps(links))
        self.assertEqual((len(good), bad), (1, 3))
        self.assertEqual(p.project(self.task, self.plan, good, {"M3"})["decisions"][0]
                         ["evidence"][0]["use"], "require")

    def test_withdrawal(self):
        result = p.project(self.task, self.plan, self.links, set())
        self.assertTrue(all(not d["evidence"] for d in result["decisions"]))

    def test_invalid_anchor(self):
        with self.assertRaises(ValueError):
            p.plan(self.task, '[{"kind":"voice","anchor":"speak for me"}]')

    def test_no_transfer_of_a_personal_view(self):
        self.assertIn("view", p.ALLOWED["voice"])
        for kind in ("fit", "choice", "independent", "style"):
            self.assertNotIn("view", p.ALLOWED[kind])


if __name__ == "__main__":
    unittest.main()
