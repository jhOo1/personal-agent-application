from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import revision_rights as rule
import judgment_results as checks
import rights_results as rights
from qamc import participant_review as participants
import participant_results as study
from qamc import revision_boundary as boundary


class Scope(unittest.TestCase):
    def setUp(self):
        self.records = [dict(memory_id=k,text=text) for k,text in
                        (("a","Cannot take stairs. A private explanation."),
                         ("b","A family story."),("c","Reservation on Wednesday."))]
        self.view = dict(assignment=dict(query="Plan my trip"),decisions=[
            dict(kind="personal",index=0,anchor="my trip",evidence=[
                dict(kind="constraint",source="a",evidence="Cannot take stairs.")])])
        self.draft = "Take stairs. Book for Tuesday."
        self.links = [["Take stairs","limit",["a","b"]],["Tuesday","complete",["c"]]]
    def form(self,arm,witness=None):
        result = rule.project(self.view,self.records,self.draft,self.links,witness,arm)
        return result[1] if result else None

    def test_rights(self):
        self.assertEqual(set(self.form("bundle")["records"]),{"a","b","c"})
        self.assertEqual(set(self.form("local")["records"]),{"a","c"})
        packet = self.form("separate")
        self.assertEqual(packet["records"],{"a":["Cannot take stairs."]})
        self.assertEqual(len(packet["links"]),1)
        self.assertEqual(packet["links"][0]["sources"],["a"])
        self.assertNotIn("explanation",str(packet))

    def test_no_transfer_to_preference(self):
        self.view["decisions"][0]["evidence"][0]["kind"]="preference"
        self.assertEqual(self.form("local"),self.form("separate"))
        self.assertEqual(set(self.form("local")["records"]),{"c"})
        self.links.pop()
        self.assertIsNone(self.form("separate"))

    def test_recheck_withdrawal(self):
        self.records[0]["text"]="Can take stairs."
        with self.assertRaises(ValueError):
            self.form("separate")
        self.view["decisions"][0]["evidence"]=[]
        self.assertIsNone(self.form("separate",{"a","c"}))
        self.links[1][2]=["b","c"]
        self.assertEqual(set(self.form("separate",{"b","c"})["records"]),{"b","c"})

    def test_review_arms(self):
        r=dict(flags=dict(public=None,private=True),changed=True,before=1,after=3)
        self.assertEqual(checks.check(r),dict(draft=False,public=False,private=True,both=False,either=True))
        for bad in (dict(changed=False),dict(flags=dict(public=None,private=None)),
                    dict(flags=dict(public=1,private=False)),dict(before=6)):
            with self.assertRaises(ValueError):
                checks.check(dict(r,**bad))

    def test_priority_requires_both(self):
        def apply(links,enabled):
            return participants.project(self.view,self.records,self.draft,links,None,enabled)
        self.assertEqual(apply(self.links,True)[1],self.form("separate"))
        self.assertEqual(apply(self.links,False)[1],self.form("bundle"))
        for link in self.links:
            self.assertEqual(apply([link],True),apply([link],False))

    def test_enforcement_does_not_reopen(self):
        def edit(links):
            return boundary.project(self.view,self.records,self.draft,links,None)
        self.assertIsNone(edit(self.links))
        self.assertIsNone(edit([self.links[0]]))
        self.assertIsNotNone(edit([self.links[1]]))
        self.links[0][2] = ["a"]
        self.assertIsNotNone(edit([self.links[0]]))
        self.assertIsNone(edit(self.links))

    def test_reader_packet(self):
        def request(a):
            return participants.inquiry(self.view,self.records,self.draft,a)
        prompt,p = request("ordinary")
        new,q = request("participant")
        self.assertEqual(p,q)
        self.assertEqual(prompt+participants.SCOPE,new)
        self.assertEqual(set(p),{"assignment","draft","records"})

    def test_no_unconfirmed_addition(self):
        self.view["decisions"][0]["evidence"] = []
        for flag in (False,True):
            self.assertIsNone(participants.project(self.view,self.records,self.draft,
                                                   self.links,{"c"},flag))

    def test_consistent_grade(self):
        before = dict(scores=dict(draft=1,linked=2),unmet=False)
        row = dict(groups=dict(bundle=0,local=1,separate=1),scores=dict(bundle=2,local=3,separate=3))
        rights.check(row,before)
        for k in ("bundle","local","separate"):
            with self.assertRaises(ValueError):
                rights.check(dict(row,scores={**row["scores"],k:1}),before)
        with self.assertRaises(ValueError):
            rights.check(row,dict(before,unmet=True))
        row["groups"].update(local=-1,separate=-1)
        with self.assertRaises(ValueError):
            rights.check(row,before)
        row["scores"].update(local=1,separate=1)
        rights.check(row,before)

    def test_rescoring_unchanged(self):
        v = dict(flags=dict(public=False,private=True),changed=False,before=3,after=2)
        with self.assertRaises(ValueError):
            checks.check(v)

    def test_writer_and_answer_reuse(self):
        info = participants.decision(self.view,self.links,None)
        stats = dict(decisions=dict.fromkeys(study.READERS,info),
                     groups=dict(zip(study.ARMS,[0,1,2,1,2])),
                     identical=dict(zip(study.ARMS,[0,1,0,1,0])),
                     scores=dict(zip(study.ARMS,[1,2,1,2,1])))
        prior = dict(closed=False,scores=dict(draft=1))
        study.match(stats,prior)
        for field in ("scores","identical","groups"):
            tampered = dict(stats[field],participant=0)
            with self.assertRaises(ValueError):
                study.match({**stats,field:tampered},prior)
        with self.assertRaises(ValueError):
            study.match(stats,dict(prior,closed=True))


if __name__=="__main__":
    unittest.main()
