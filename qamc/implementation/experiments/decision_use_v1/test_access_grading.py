"""Test privacy-preserving partial levels, complete paired effects and grade coverage."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import access_grading_results as study
from veto_resume import canonical


class EditorialGrading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t, g, draft, facts, _, active = study.main.select(study.load("router_audit"))
        rows = study.load("editor_access")["rows"]
        cls.reference = study.grade_view(t, draft, active, rows)
        cls.active = active
        cls.others = [k for k in cls.reference if k not in active]
        cls.source = rows
        cls.tracks = t

    def test_keeps_siblings(self):
        self.assertEqual(len(self.others), 80)
        self.assertEqual(sum(len(r) for r in self.reference.values()), 560)
        self.assertTrue(all(set(self.reference[k]) == {"draft"} for k in self.others))

    def test_identical_judges_reproduce_first(self):
        data = dict(version=study.LOCK, judges=dict.fromkeys(study.EXTRA, self.reference))
        result = study.report(data, intervals=False)
        primary = study.load("editor_access_stats")["comparisons"]
        for sub in result["by_grader"].values():
            for name in ("restore", "withhold", "retention"):
                for k in ("gained", "lost", "mean", "flip"):
                    self.assertEqual(primary[name][k], sub["changes"][name][k])

    def test_incomplete_task(self):
        rows = copy.deepcopy(self.reference)
        del rows[self.others[0]]
        with self.assertRaises(ValueError):
            study.validate(rows, self.reference, self.source, self.tracks)

    def test_control_missing(self):
        rows = copy.deepcopy(self.reference)
        k = next(iter(self.active))
        del rows[k][study.ARMS[self.active[k]][1]]
        with self.assertRaises(ValueError):
            study.validate(rows, self.reference, self.source, self.tracks)

    def test_same_text_requires_same_grade(self):
        rows = copy.deepcopy(self.reference)
        k = next(k for k in self.active if self.active[k] == "personal" and
                 self.source[k]["groups"]["existing"] == self.source[k]["groups"]["flat"])
        rows[k]["flat"] = 1 + rows[k]["existing"] % 3
        with self.assertRaises(ValueError):
            study.validate(rows, self.reference, self.source, self.tracks)

    def test_no_freeform_repair(self):
        for text in ('{"rating":"2","rating":1}', '{"rating":"2.0"}',
                     'The score is 3', '{"rating":"2 or 3"}', '{"rating":3}'):
            with self.assertRaises(ValueError):
                canonical(text)
        self.assertEqual(canonical('{"rating":"2"}'), '{"rating": 2}')


if __name__ == "__main__":
    unittest.main()
