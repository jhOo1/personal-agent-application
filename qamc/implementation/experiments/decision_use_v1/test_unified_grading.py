import unittest
from copy import deepcopy
import unified_grading_results as scoring


class IntegratedGrading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.base, cls.routes = scoring.recover()

    def test_checks_even_tied_answers(self):
        tied = next(k for k, v in self.base.items()
                    if v["candidate"]["Macro"] == v["v41"]["Macro"])
        with self.assertRaises(ValueError):
            scoring.summarize(self.rows, {k: v for k, v in self.base.items() if k != tied}, self.routes)

    def test_rejects_incoherent_grades(self):
        label = next(k for k in self.base if "-multi-" in k)
        positions = next(r["positions"] for r in self.rows if r["label"] == label)
        changed = deepcopy(self.base[label])
        changed["candidate"].update(Macro=0, Micro=positions)
        with self.assertRaises(ValueError):
            scoring.validate(changed, positions)

    def test_fractional_severity_but_discrete_hits(self):
        pair = deepcopy(next(v for k, v in self.base.items() if "-single-" in k))
        pair["candidate"]["Judge"] = 0.5
        scoring.validate(pair, 1)
        for field, value in (("Micro", 0.5), ("Macro", True), ("Judge", float("nan")),
                             ("LF", True), ("VG", 5.5)):
            with self.assertRaises(ValueError):
                scoring.validate(dict(pair, candidate={**pair["candidate"], field: value}), 1)

    def test_full_panel_denominators(self):
        result = scoring.summarize(self.rows, self.base, self.routes)
        obs = result["changed"]
        self.assertEqual(obs["n"], 86)
        self.assertEqual(result["paired"]["Macro"]["delta"], round(100 * obs["net"] / 600, 4))
        delta = obs["totals"]["candidate"]["Micro"] - obs["totals"]["v41"]["Micro"]
        self.assertEqual(result["paired"]["Micro"]["delta"], round(100 * delta / 1906, 4))
        self.assertEqual(result["paired"], scoring.load("unified_stats")["advice"]["panels"]["retest"]["full"]["paired"])
