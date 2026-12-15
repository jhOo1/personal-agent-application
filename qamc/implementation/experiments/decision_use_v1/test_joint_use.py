from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import joint_use as policy
import joint_results as results


class Roles(unittest.TestCase):
    def setUp(self):
        self.view = dict(assignment=dict(query="An event for Alex"),decisions=[dict(
            index=0,evidence=[dict(source=k,kind="preference") for k in ("a","b")])])
        self.records = [dict(memory_id=k,text=t) for k,t in
                        (("a","Likes green"),("b","Likes blue"),("c","No incense"))]
        self.request = policy.inquiry(self.view,self.records,"Alex")[1]
        self.input = self.view,self.records,"Alex"

    def test_owner(self):
        p = policy.parse(self.request,'["beneficiary", [], ["c"]]')
        for arm in ("withdraw","restrict"):
            self.assertIs(policy.project(*self.input,p,arm),self.view)
        self.assertNotEqual(policy.project(*self.input,p,"untyped"),self.view)

    def test_joint(self):
        p = policy.parse(self.request,'["joint", [], ["c"]]')
        low = policy.project(*self.input,p,"withdraw")
        rich = policy.project(*self.input,p,"restrict")
        self.assertEqual(low["decisions"][0]["evidence"],[])
        self.assertEqual([e["source"] for d in rich["decisions"] for e in d["evidence"]],["c"])
        self.assertEqual(rich,policy.project(*self.input,p,"untyped"))
        with self.assertRaises(ValueError):
            policy.project(self.view,self.records[:2],"Alex",p,"restrict")

    def test_preserve(self):
        for p in (None,("other",set(),set()),("joint",{"b"},{"c"})):
            for arm in ("withdraw","restrict","untyped"):
                self.assertIs(policy.project(*self.input,p,arm),self.view)

    def test_bad_witness(self):
        for text in ('["joint",["ghost"],[]]','["joint",[],["b","b"]]','["bad",[],[]]'):
            with self.assertRaises(ValueError):
                policy.parse(self.request,text)

    def test_shared_packet(self):
        prior = dict(screen="shared",scores={"repeat":2})
        row = dict(role="joint",other=0,limits=1,groups=dict(zip(results.ARMS,[0,1,2,2])),
                   scores=dict(zip(results.ARMS,[2,3,1,1])))
        results.validate(row,prior,False)
        for bad in (dict(other=1),dict(limits=0),dict(role="beneficiary"),
                    dict(scores=dict(row["scores"],untyped=3)),
                    dict(scores=dict(row["scores"],repeat=1))):
            with self.assertRaises(ValueError):
                results.validate(dict(row,**bad),prior,False)

    def test_replication_keeps_same_input_grades_together(self):
        prior = dict(screen="shared",scores={"repeat":2})
        row = dict(role="beneficiary",other=2,limits=0,groups=dict.fromkeys(results.ARMS,0),
                   scores=dict.fromkeys(results.ARMS,1))
        results.validate(row,prior,False,fresh=True)
        with self.assertRaises(ValueError):
            results.validate(row,prior,False)
        with self.assertRaises(ValueError):
            results.validate(dict(row,scores={}),prior,False,fresh=True)
        with self.assertRaises(ValueError):
            results.validate(dict(row,scores=dict(row["scores"],withdraw=2)),
                             prior,False,fresh=True)


if __name__=="__main__":
    unittest.main()
