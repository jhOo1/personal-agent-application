"""Tests for mutually exclusive editing, source checks and full-task replay."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/"src")]
from qamc import repair_router as router
import router_results as read
from support_results import load


class TestRepairRouter(unittest.TestCase):
    def setUp(self):
        self.view=dict(assignment=dict(query="Assess my meeting"),decisions=[
            dict(index=0,kind="personal",anchor="my meeting",evidence=[])])
        self.people=[dict(memory_id="a",text="I like the chair."),dict(memory_id="b",text="We met in May.")]
        self.claim=dict(test="interpretation",source="a",quote="like the chair",anchor="meeting")
        self.props=[dict(d=0,kind="situation",id=k) for k in ("a","b")]
        self.draft="The discussion was a success."

    def test_binding(self):
        args = self.view,self.people,self.draft,[],self.claim
        self.assertEqual(router.review(*args)[0],"check")
        self.assertIsNone(router.edit(*args,authorized=False))
        self.assertIsNone(router.edit(*args,authorized=1))
        focused = router.edit(*args,authorized=True)
        general = router.edit(*args,authorized=True,focused=False)
        self.assertEqual(focused[0],general[0])
        self.assertEqual(set(focused[1]),{"draft","focus","check","assignment"})
        self.assertNotIn(self.claim["quote"],str(focused))
        self.assertNotEqual(focused,general)

    def test_personal_preempts_review(self):
        args = self.view,self.people,self.draft,self.props,self.claim
        self.assertEqual(router.review(*args)[0],"personal")
        self.assertIsNone(router.edit(*args,authorized=True,corrections=[]))

    def test_retract(self):
        args = self.view,self.people[1:],self.draft,[],self.claim
        self.assertEqual(router.review(*args),("keep",None))
        self.assertIsNone(router.edit(*args,authorized=True))

    def test_corrupt_quote(self):
        with self.assertRaises(ValueError):
            router.route(self.view,self.people,[],dict(self.claim,quote="not present"))

    def test_conditional_replay(self):
        data=load("router_audit")
        stats=read.report(data,False)
        self.assertEqual(stats["counts"],load("router_stats")["counts"])
        t,g,panels,used=read.apply(data)
        self.assertFalse(used["personal"]&used["check"])
        self.assertEqual(used["combined"],used["personal"]|used["check"])
        self.assertEqual(len(used["combined"]),160)
        bad=deepcopy(data)
        bad["assignments"].popitem()
        with self.assertRaises(ValueError):
            read.apply(bad)


if __name__=="__main__":
    unittest.main()
