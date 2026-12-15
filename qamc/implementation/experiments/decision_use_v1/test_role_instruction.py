import copy
import unittest

import role_instruction_results as trial


class InstructionTest(unittest.TestCase):
    def setUp(self):
        self.parents = trial.parent.prepare(trial.load("intent"),trial.load("intent_meta"))
        self.rows = {r["label"]: dict(fresh=0, scores={a: r["scores"]["v41"] for a in trial.ACTIONS})
                     for r in self.parents if r["order"]=="BCA" or r["groups"]["first"]}
        self.data = dict(version=trial.LOCK,inputs=trial.INPUTS,rows=self.rows)

    def test_all_denominators_and_reuse(self):
        result = trial.report(self.data)
        self.assertEqual([x["controls_on"] for x in result["trials"].values()], [15,20,52])
        for name, panel in result["trials"].items():
            self.assertEqual(panel["panel"][name+"_optional"],panel["panel"]["v41"])
        self.assertEqual(result["trials"]["verified"]["compiled_minus_control"]["optional"]["net"],11)

    def test_bypassing_the_link_changes_only_one_arm(self):
        without = next(r for r in self.parents if r["order"]=="BCA" and not r["groups"]["first"])
        changed = self.rows[without["label"]]["scores"]
        changed["decisive"] = dict(changed["decisive"],Micro=1-changed["decisive"]["Micro"],
                                   Macro=1-changed["decisive"]["Macro"])
        out = trial.tabulate(self.parents,self.data)
        target = next(r["scores"] for r in out if r["label"]==without["label"])
        self.assertEqual(target["verified_decisive"],target["v41"])
        self.assertNotEqual(target["bypass_decisive"],target["v41"])
        self.assertEqual(target["broad_decisive"],target["v41"])

    def test_no_filtering_or_invalid_grade(self):
        bad = copy.deepcopy(self.data)
        del bad["rows"][next(iter(self.rows))]
        with self.assertRaises(ValueError):
            trial.validate(self.parents,bad)
        bad = copy.deepcopy(self.data)
        next(iter(bad["rows"].values()))["scores"]["optional"]["Macro"] = 3
        with self.assertRaises(ValueError):
            trial.validate(self.parents,bad)


if __name__ == "__main__":
    unittest.main()
