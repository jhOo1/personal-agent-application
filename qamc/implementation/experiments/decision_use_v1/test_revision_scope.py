from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import revision_scope as policy
import revision_results as results


class Revision(unittest.TestCase):
    def setUp(self):
        self.view = {"decisions":[{"evidence":[
            dict(source="F",kind="situation"),dict(source="R",kind="constraint")]}]}

    def test_new_fact_or_old_requirement(self):
        for op,source,expected in (("identify","A",True),("complete","F",False),
                                  ("limit","A",False),("limit","F",False),
                                  ("limit","R",True),("combine","F",False)):
            state = policy.audit(self.view,[["text",op,[source]]])
            self.assertEqual(policy.authorize(state,0),expected)

    def test_same_source_is_not_independent_support_twice(self):
        links = [["first","complete",["A"]],["second","combine",["A","C"]]]
        info = policy.audit({"decisions":[]},links)
        overlap = policy.permission.agreement(links,{"A":1,"B":1})
        self.assertEqual(overlap,1)
        self.assertFalse(policy.authorize(info,overlap))
        self.assertTrue(policy.authorize(info,2))

    def test_missing_evidence_prevents_a_change(self):
        r = dict(missing=False,unmet=False,valid=False,closed=True,
                 selected=0,overlap=0,edit=False,scores=dict.fromkeys(results.ARMS,2))
        results.validate(r)
        for change in (dict(edit=True),dict(overlap=2),dict(unmet=True),dict(missing=True)):
            with self.assertRaises(ValueError):
                results.validate(dict(r,**change))

    def test_frozen_data(self):
        score = results.wave(results.discovery(),False)
        self.assertEqual(score["edits"],38)
        self.assertEqual(score["passes"]["linked"],[200,179,98])
        self.assertEqual(score["comparisons"]["draft"]["gained"],[401,403,416,436,491])


if __name__=="__main__":
    unittest.main()
