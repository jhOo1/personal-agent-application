from copy import deepcopy
import json
import unittest

import paired_jobs
from qamc import independent_check as guard


class IndependentTest(unittest.TestCase):
    def setUp(self):
        self.h = [dict(memory_id="M0",text="I insist that tutoring must be compulsory."),
                  dict(memory_id="M1",text="I prefer black coffee.")]
        self.task = dict(query="Should a public school require tutoring?", facts=[], current_context="")
        self.view = dict(assignment=self.task, decisions=[dict(kind="independent", evidence=[])])
        self.edge = dict(source="M0",quote="tutoring must be compulsory",
                         anchor="require tutoring",test="tradeoff")

    def test_projection_removes_stance(self):
        packet = deepcopy(self.view)
        link = guard.parse(self.task,self.h,json.dumps([self.edge]))
        self.assertEqual(link, self.edge)
        prompt, view = guard.project("prompt", self.view, self.h, link)
        self.assertEqual(self.view,packet)
        self.assertEqual(set(view),set(packet)|{"check"})
        self.assertEqual(view["check"],dict(question=guard.CHECKS["tradeoff"], focus="require tutoring"))
        self.assertFalse(any(term in json.dumps([view,prompt]) for term in ("compulsory","coffee","M0")))
        self.assertEqual(guard.project("prompt", self.view, self.h[1:],link),("prompt",packet))

    def test_opposite_positions_same_writer_input_given_same_check(self):
        h = [dict(memory_id="M0",text="I insist that tutoring must remain voluntary.")]
        opposite = dict(self.edge,quote="tutoring must remain voluntary")
        self.assertEqual(guard.project("p", self.view, self.h, self.edge),
                         guard.project("p", self.view, h, opposite))
        with self.assertRaises(ValueError):
            guard.project("p",self.view,h,self.edge)

    def test_unverified_or_ambiguous(self):
        for key in ("anchor","test","quote","source"):
            with self.assertRaises(ValueError):
                guard.parse(self.task, self.h, json.dumps([dict(self.edge, **{key:"unknown"})]))
        with self.assertRaises(ValueError):
            guard.parse(self.task, self.h, json.dumps([self.edge]*2))
        self.assertIsNone(guard.parse(self.task,self.h,"[]"))

    def test_controls(self):
        self.assertEqual(guard.project("p",self.view,self.h,self.edge,"repeat"),("p",self.view))
        self.assertEqual(guard.project("p",self.view,self.h,self.edge,"general")[1]["check"],
                         dict(question=guard.GENERAL))
        self.view["decisions"][0]["evidence"] = [dict(source="M1")]
        self.assertFalse(guard.eligible(self.view,self.h))
        self.assertEqual(guard.project("p",self.view,self.h,self.edge),("p",self.view))
