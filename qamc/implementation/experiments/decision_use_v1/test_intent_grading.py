import unittest
from copy import deepcopy

from support_results import load
import intent_grading_results as grading


class AdditionalJudges(unittest.TestCase):
    def setUp(self):
        self.rows = grading.base.prepare(load("intent"),load("intent_meta"))
        self.scores = {r["label"]:{a:r["scores"][a] for a in grading.ARMS}
                       for r in self.rows if r["groups"]["strict"]}

    def test_agrees_with_original(self):
        stats = grading.comparisons(self.rows, self.scores)
        for b in ("v41","flat","plan"):
            expected = load("intent_stats")["paired"]["strict_"+b if b!="v41" else b]
            for k,v in expected.items():
                self.assertEqual(stats["delta"][b][k],v)

    def test_no_trigger_dropped(self):
        self.scores.pop(next(iter(self.scores)))
        with self.assertRaises(ValueError):
            grading.comparisons(self.rows,self.scores)

    def test_equal_interventions_cancel(self):
        same = deepcopy(self.scores)
        for scores in same.values():
            scores["strict"] = scores["v41"]
        stats = grading.comparisons(self.rows,same)
        self.assertEqual(stats["delta"]["v41"]["ci"],[0,0])
