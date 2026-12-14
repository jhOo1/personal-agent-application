import json
import unittest
import paired_jobs
from qamc import referent as r
from referent_recovery_run import recover


class Referents(unittest.TestCase):
    def setUp(self):
        self.t = dict(query="Suggest a gift for my sister", current_context="", facts=[], hidden="secret")
        self.edge = dict(source="s", kind="situation", evidence="She is starting a garden.", use="personal")
        self.view = dict(assignment=self.t, decisions=[
            dict(index=0, kind="personal", anchor="my sister", evidence=[]),
            dict(index=1, kind="choice", anchor="gift", evidence=[])])
        a, b = self.view["decisions"]
        self.scoped = dict(self.view, decisions=[dict(a, evidence=[
            self.edge, dict(self.edge, kind="view"), dict(self.edge, kind="preference")]),
            dict(b, evidence=[self.edge])])
        self.proposals = r.candidates(self.scoped, False)

    def test_only_circumstances(self):
        self.assertEqual(len(self.proposals), 1)
        self.assertFalse(r.candidates(self.scoped, True))
        _, wire = r.inquiry(self.t, self.proposals, "resolve")
        self.assertNotIn("secret", json.dumps(wire))
        self.assertEqual(wire["facts"][0]["quote"], self.edge["evidence"])

    def test_anchored_permission(self):
        self.assertEqual(r.parse(self.t, self.proposals, '[[0,"my sister"]]'), [0])
        for bad in ('[[1, "sister"]]', '[[false, "gift"]]', '[[0, "father"]]',
                    '[[0,"gift"],[0,"gift"]]', '["sister"]'):
            with self.assertRaises(ValueError):
                r.parse(self.t, self.proposals, bad)

    def test_background_only(self):
        args = "base", self.view, self.scoped, False
        self.assertEqual(r.project(*args, []), ("base", self.view))
        prompt, result = r.project(*args, [0])
        self.assertTrue(prompt.endswith(r.GUIDANCE))
        item = result["decisions"][0]["evidence"][0]
        self.assertEqual(item["evidence"], self.edge["evidence"])
        self.assertEqual(item["source"], self.edge["source"])
        self.assertFalse(result["decisions"][1]["evidence"])
        self.assertFalse(self.view["decisions"][0]["evidence"])
        self.assertEqual(r.project(prompt, result, self.scoped, False, [0]), (prompt, result))

    def test_outer_list_only(self):
        self.assertEqual(recover(self.t, self.proposals, '[0,"my sister"]'), [0])
        items = self.proposals * 2
        self.assertEqual(recover(self.t, items, '[1,"sister"], [0,"gift"]'), [0, 1])
        for bad in ('[0,"my father"]', '[0,"sister"],[0,"gift"]', '[2,"sister"]',
                    '[0,"gift"] ok', '[[0,"gift"]]', '0,"sister"', '[false,"gift"]'):
            with self.assertRaises(ValueError):
                recover(self.t, items, bad)

    def test_cannot_reinsert_unavailable_record(self):
        for scoped, active in [(self.view, False), (self.scoped, True),
                               (dict(self.scoped, assignment={}), False)]:
            with self.assertRaises(ValueError):
                r.project("base", self.view, scoped, active, [0])
