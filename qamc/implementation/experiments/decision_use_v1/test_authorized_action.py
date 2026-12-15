"""Exercise each source visibility boundary without a model or any benchmark data."""
import json
import unittest
from unittest.mock import patch

from paired_jobs import base, wire
import authorized_action as api


class TestAuthorizedAction(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Choose a venue. Compare the reviews.", current_context="", facts=[])
        self.h = [dict(memory_id="m", text="I prefer quiet places."),
                  dict(memory_id="n", text="I usually walk.")]
        self.view = dict(assignment=self.task, decisions=[
            dict(index=i, kind="choice", anchor="venue", evidence=[
                dict(source="m", evidence="quiet", kind="preference", use=direction)])
            for i, direction in enumerate(["look for", "rank"])
        ])
        self.req = wire(base.WRITE, self.view, 8192)

    def test_record_vs_decision(self):
        a = api.authorize("compile", self.req, self.task, self.h)
        self.assertEqual(a.restrict({"m"}).render(), self.req)
        self.assertEqual(a.restrict({"m"}).restrict({"n"}), a.restrict([]))
        self.assertEqual(a.restrict([]).restrict({"m", "n"}), a.restrict([]))
        b = a.withdraw("m", 0)
        self.assertEqual(b.sources, a.sources)
        self.assertEqual(b.withdraw("m", 1), a.restrict([]))
        self.assertNotEqual(b.render(), self.req)
        self.assertIsNotNone(a.restrict([]).render())
        reread = api.authorize("reconsider", self.req, self.task, self.h[:1])
        self.assertIsNone(reread.restrict([]).render())

    def test_stale_input(self):
        for bad in (self.h[1:], self.h * 2, [dict(memory_id="m", text="I love jazz.")]):
            with self.assertRaises(ValueError):
                api.authorize("compile", self.req, self.task, bad)
        with self.assertRaises(ValueError):
            api.authorize("compile", self.req, dict(self.task, query="Which venue?"), self.h)

    def test_review_only(self):
        control = api.Action("check", self.task, "A place")
        req = control.render()
        got = api.authorize("check", req, self.task, self.h, control.draft)
        self.assertEqual(got.restrict([]).render(), req)
        self.assertNotIn("quiet", json.dumps(req))
        for key in ("focus", "private_statement", "check", "draft"):
            request = control.render()
            msg = request["messages"][1]
            msg["content"] = json.dumps(dict(json.loads(msg["content"]), **{key: "quiet"}))
            with self.assertRaises(ValueError):
                api.authorize("check", request, self.task, self.h, control.draft)

    def test_personal_edit(self):
        original = api.Action("personal", self.task, "Draft", (api.Use("n", "restore", self.h[1]["text"]),))
        got = api.authorize("personal", original.render(), self.task, self.h, "Draft")
        self.assertEqual(got, original)
        self.assertIsNone(got.restrict({"m"}).render())
        self.assertNotIn("quiet", json.dumps(got.render()))

    def test_letter(self):
        records = [dict(memory_id="b", text="User prefers concise responses"),
                   dict(memory_id="e", text="User prefers using bold text to emphasize key points")]
        req = api.incumbent.core.base.message(self.task, records, "Draft")
        a = api.authorize("edit", req, self.task, records, "Draft")
        self.assertEqual(a.sources, {"b", "e"})
        self.assertIsNone(a.restrict({"e"}).render())
        self.assertEqual(a.restrict({"b"}).render(),
                         api.incumbent.core.base.message(self.task, records[:1], "Draft"))

    def test_keep(self):
        with patch.object(api, "retry_writer") as write:
            action = api.authorize("keep", None, self.task, [])
            self.assertEqual(api.execute(None, "x", action, "Draft"), "Draft")
            write.assert_not_called()
            with self.assertRaises(ValueError):
                api.execute(None, "x", action, "")
