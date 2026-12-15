"""Offline tests for decision replay, additional judges and sibling handling."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import branch_replay as branches
import bound_grade_results as grade
from support_results import load


class TestAblation(unittest.TestCase):
    def test_replayed_counts(self):
        self.assertEqual(branches.report(),load("branch_replay"))

    def test_unmatched_branch(self):
        with self.assertRaises(ValueError):
            branches.switch([],{},{"a":"general"},{"specialist"})

    def test_outcomes(self):
        d = grade.primary.report(load("bound_check"), intervals=False)
        self.assertEqual(d["counts"],load("bound_check_stats")["counts"])
        self.assertEqual(d["differences"]["bound_vs_full"]["gained"],[])
        self.assertEqual(d["differences"]["bound_vs_full"]["lost"],[])

    def test_missing_and_changed_siblings(self):
        draws = {"001-0":(1,0),"001-1":(1,1),"001-2":(1,2)}
        rows = {k:dict(scores=dict.fromkeys(grade.ARMS,1),repaired=0) for k in draws}
        self.assertEqual(grade.validate({"rows":{}}, rows, draws), (0,3))
        rows["001-1"]["scores"]["bound"] = 3
        with self.assertRaises(ValueError):
            grade.validate({"rows":{}},rows,draws)
        del rows["001-1"]
        with self.assertRaises(ValueError):
            grade.validate({"rows":{}},rows,draws)

    def test_primary_difference_recovery(self):
        data = load("bound_check")
        _,_,_,panel,_ = grade.primary.reconstruct(data)
        affected,draws = grade.assignments(data,panel)
        self.assertEqual((len(affected),len(draws)),(27,49))
        rows = {k:dict(scores={a:panel[a][i][j] for a in grade.ARMS},repaired=0)
                for k,(i,j) in draws.items()}
        same = dict(version=grade.LOCK,judges=dict.fromkeys(grade.GRADERS, rows))
        result = grade.report(same,intervals=False)
        self.assertEqual(result["texts"],113)
        for j in result["judges"].values():
            self.assertEqual(j["differences"]["bound_vs_draft"]["mean"],1.6667)


if __name__ == "__main__":
    unittest.main()
