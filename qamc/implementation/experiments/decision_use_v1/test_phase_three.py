import copy
import json
import unittest

import frontier_run
from qamc import message_focus as focus
from support_results import load
import focus_results
import referent_results


class Focus(unittest.TestCase):
    def test_same_messages(self):
        draft = {"messages": [{"role":"system", "content":"base"}, {"role":"user", "content":json.dumps({
            "assignment":"Call", "draft":"Tomorrow", "author_style":[{"preference":"short and simple"}]})}]}
        copy_draft = copy.deepcopy(draft)
        controls = [focus.request(draft, arm) for arm in ("trim","action")]
        self.assertEqual(draft, copy_draft)
        self.assertNotEqual(controls[0], controls[1])
        for spec in controls:
            self.assertEqual(spec["messages"][1], draft["messages"][1])
            self.assertIn(focus.SHORT, spec["messages"][0]["content"])

    def test_pairing(self):
        original = {r["i"]: r["results"]["together"] for r in load("joint_edit")["cases"]}
        rows = [dict(i=r["i"], assignment=r["task"], trim=original[r["i"]], action=original[r["i"]])
                for r in load("letter_panel")["rows"] if r["draw"] == 1 and r["i"] in original]
        data = dict(version=focus_results.LOCK, panel="pilot", rows=rows)
        stats = focus_results.report(data)
        self.assertFalse(stats["screen"])
        self.assertEqual(stats["versus"]["trim"]["pp"], 0)
        rows[0]["assignment"] += 1
        with self.assertRaises(ValueError):
            focus_results.report(data)

    def test_unshared_scores(self):
        row = dict(n=1, choices=dict(direct=[], resolve=[0]),
                   groups=dict(guide=1, repeat=0, direct=0, resolve=2),
                   scores=dict(guide=4, repeat=1, direct=1, resolve=3))
        referent_results.validate_row(row)
        row["scores"]["repeat"] = 2
        with self.assertRaises(ValueError):
            referent_results.validate_row(row)

    def test_illegal_reference(self):
        row = dict(n=1, choices=dict(direct=[], resolve=[1]), groups={}, scores={})
        with self.assertRaises(ValueError):
            referent_results.validate_row(row)
