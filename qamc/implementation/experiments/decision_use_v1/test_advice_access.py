"""Exercise the controller's advice accounting without model calls or private text."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import advice_access_results as results


class AdviceEdits(unittest.TestCase):
    def setUp(self):
        self.base = dict.fromkeys(results.source.FIELDS, 0)
        self.improved = dict(self.base, Micro=1, Macro=1)
        self.item = dict(path="check", authorized=True, invalid=False,
                         groups=dict(draft=0, editor=1, specific=0),
                         scores=dict(draft=self.base, editor=self.improved, specific=self.base))

    def test_valid(self):
        results.validate(self.item, self.base, 1)
        kept = dict(self.item, path="keep", authorized=False, invalid=True,
                    groups=dict.fromkeys(results.ARMS, 0), scores=dict.fromkeys(results.ARMS, self.base))
        results.validate(kept, self.base, 1)

    def test_duplicate_text_disagreement(self):
        damaged = deepcopy(self.item)
        damaged["scores"]["specific"] = self.improved
        with self.assertRaises(ValueError):
            results.validate(damaged, self.base, 1)

    def test_different_initial_score(self):
        with self.assertRaises(ValueError):
            results.validate(self.item, self.improved, 1)

    def test_bad_transition(self):
        for change in (dict(path="keep"), dict(authorized=False), dict(invalid=True),
                       dict(groups=dict(self.item["groups"], editor=2)), dict(authorized=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                results.validate(dict(self.item, **change), self.base, 1)

    def test_complete_pass_requires_all_positions(self):
        with self.assertRaises(ValueError):
            results.validate(self.item, self.base, 2)

    def test_full_panel_includes_untouched_rows(self):
        cases = [dict(label=k, scores=dict(v41=self.improved)) for k in "abc"]
        first = {k:dict(candidate=self.base) for k in "ab"}
        changes = {"a": self.item}
        draft = results.panel(cases, first, changes, "editor", "draft")
        original = results.panel(cases, first, changes, "editor", "v41")
        self.assertEqual([r["changed"] for r in draft], [True, False, False])
        self.assertEqual([r["changed"] for r in original], [True, True, False])
        self.assertEqual([r["scores"]["one_record"]["Macro"] for r in draft], [1, 0, 1])
        self.assertEqual([r["scores"]["v41"]["Macro"] for r in draft], [0, 0, 1])
        self.assertEqual([r["scores"]["v41"]["Macro"] for r in original], [1, 1, 1])

    def test_archive_roster(self):
        rows, base, paths = results.source.recover()
        self.assertEqual(len(results.screen(paths)), 28)
        self.assertEqual(len(base), 86)
        original = results.panel(rows, base, {}, "draft", "v41")
        stats = results.source.prior.describe(original)
        prior = results.load("unified_stats")["advice"]["panels"]["retest"]["full"]
        for k in stats:
            self.assertEqual(stats[k], prior[k])


if __name__ == "__main__":
    unittest.main()
