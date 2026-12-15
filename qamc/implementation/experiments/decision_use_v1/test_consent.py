from pathlib import Path
import sys
import unittest
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import shared_consent as rule
import consent_results as metrics


class Consent(unittest.TestCase):
    def setUp(self):
        self.task = {"query":"Pick an outing for my brother and me."}
        self.who = "my brother"
        self.view = dict(assignment=self.task,decisions=[dict(index=0,evidence=[
            dict(source=k,kind="preference",use="Choose this") for k in ("p","q")])])
        self.records = [dict(memory_id=k,text=t) for k,t in (
            ("p","Like the hills"),("q","Like the lake"),("r","Cannot climb stairs"))]

    def test_only_the_question_changes(self):
        p,d = rule.inquiry(self.task,self.records,self.who,"direct")
        alt,other = rule.inquiry(self.task,self.records,self.who,"counter")
        self.assertEqual(p.replace(rule.DIRECT,rule.COUNTER),alt)
        self.assertEqual(d,other)
        for v in [["unilateral",["r","r"]],["unilateral",["x"]],["ok",[]],["covered",[0]]]:
            with self.assertRaises(ValueError):
                rule.parse(d,json.dumps(v))
        self.assertEqual(rule.parse(d,'["unilateral",["r"]]'),("unilateral",{"r"}))

    def test_no_authority_to_change(self):
        for who,mode in (("","unilateral"),(self.who,"covered"),(self.who,"invalid")):
            self.assertIs(rule.project(self.view,self.records,who,mode,{"p"}),self.view)
        self.view["decisions"][0]["evidence"][1]["source"]="p"
        self.assertIs(rule.project(self.view,self.records,self.who,"unilateral",{"r"}),self.view)

    def test_no_detached_guidance(self):
        out = rule.project(self.view,self.records,self.who,"unilateral",{"r"})
        self.assertEqual(out["decisions"][0]["evidence"],[])
        self.assertEqual(out["decisions"][1]["evidence"],[
            dict(source="r",evidence="Cannot climb stairs",kind="constraint",use=rule.USE)])
        self.assertEqual(len(self.view["decisions"][0]["evidence"]),2)
        with self.assertRaises(ValueError):
            rule.project(self.view,self.records,self.who,"unilateral",{"x"})


class Metrics(unittest.TestCase):
    def test_complete_grades_on_one_arm_switch(self):
        keep = dict(mode="covered",kept=1,changed=False)
        change = dict(mode="unilateral",kept=2,changed=True)
        row = dict(screen="shared",same=False,decisions=dict(direct=keep,counter=change),
                   scores=dict(repeat=1,direct=1,counter=3))
        self.assertTrue(metrics.check(row,False)["changed"]["counter"])
        for update in (dict(same=True),dict(scores={}),dict(screen="other"),
                       dict(scores=dict(row["scores"],direct=2))):
            with self.assertRaises(ValueError):
                metrics.check(dict(row,**update),False)

    def test_no_new_cases_in_the_old_panel(self):
        idle = dict(mode="ineligible",kept=0,changed=False)
        row = dict(screen="ineligible",same=True,decisions=dict.fromkeys(metrics.TESTS,idle),scores={})
        with self.assertRaises(ValueError):
            metrics.check(row,False)
        with self.assertRaises(ValueError):
            metrics.check(dict(row,size=4),True)


if __name__=="__main__":
    unittest.main()
