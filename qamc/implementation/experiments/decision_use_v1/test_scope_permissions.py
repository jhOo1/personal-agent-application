"""Offline permission checks on the existing writer interface."""
from dataclasses import replace
import unittest

import authorized_action as api
from scope_permissions import Level, Permissions


class TestPermissions(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Choose a venue. Compare reviews.", current_context="", facts=[])
        self.records = [dict(memory_id="m", text="I prefer quiet places."),
                        dict(memory_id="n", text="I usually walk.")]
        self.a = api.Action("compile", self.task, uses=(
            api.Use("m", 0, "quiet", "preference", "select"),
            api.Use("m", 0, "places", "preference", "explain"),
            api.Use("m", 1, "quiet", "preference", "rank"),
            api.Use("n", 1, "walk", "habit", "compare")),
            outline=((0, "choice", "venue"), (1, "choice", "reviews")), instruction="Write")
        self.p = Permissions.from_action(self.a)

    def test_pair_limits(self):
        p = self.p.limit("m", 0, Level.INSPECT).limit("n", 1, Level.INACTIVE)
        self.assertEqual(p.inspection_uses(self.a), self.a.uses[:3])
        self.assertEqual(p.editor(self.a), self.a.withdraw("m", 0).withdraw("n", 1))
        self.assertEqual(self.p.level("m", 0), Level.EVIDENCE)
        self.assertEqual(p.level("m", 0), Level.INSPECT)
        self.assertEqual(p.level("n", 0), Level.INACTIVE)
        for pair in (("m", 0), ("n", 1), ("n", 0)):
            self.assertEqual(p.limit(*pair, Level.EVIDENCE), p)
        self.assertEqual(p.limit("m", 0, Level.INACTIVE).inspection_uses(self.a), self.a.uses[2:3])

    def test_stale_action(self):
        for change in (dict(quote="places"), dict(purpose="rank"), dict(kind="habit"), dict(target=2)):
            altered = replace(self.a, uses=(replace(self.a.uses[0], **change), *self.a.uses[1:]))
            for apply in (self.p.editor, self.p.inspection_uses):
                with self.assertRaises(ValueError):
                    apply(altered)
        self.task["facts"].append("New task context")
        for apply in (self.p.editor, self.p.inspection_uses):
            with self.assertRaises(ValueError):
                apply(self.a)

    def test_writer_compatibility(self):
        style = [dict(memory_id="b", text="User prefers concise responses")]
        letter = api.incumbent.core.base.message(self.task, style, "Draft")
        for action in (self.a, replace(self.a, path="reconsider"),
                       replace(self.a, path="check_authority", uses=()),
                       api.Action("keep", self.task), api.Action("check", self.task, "Draft"),
                       api.Action("personal", self.task, "Draft",
                                  (api.Use("n", "restore", self.records[1]["text"]),)),
                       api.authorize("edit", letter, self.task, style, "Draft")):
            with self.subTest(path=action.path):
                request = action.render()
                records = style if action.path == "edit" else self.records
                a = api.authorize(action.path, request, self.task, records, action.draft)
                p = Permissions.from_action(a)
                self.assertEqual(p.editor(a).render(), request)
                for u in a.uses:
                    p = p.limit(u.source, u.target, Level.INSPECT)
                self.assertEqual(p.inspection_uses(a), a.uses)
                self.assertEqual(p.editor(a).render(), a.restrict([]).render())
