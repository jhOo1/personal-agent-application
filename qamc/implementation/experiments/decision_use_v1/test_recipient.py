import json
import unittest

import paired_jobs
import recipient_results as scoring
from qamc import recipient_edit as policy


class TestEdit(unittest.TestCase):
    def setUp(self):
        data = dict(draft="Draft", assignment="Request",
                    author_style=[dict(source="a", preference="I like short and simple messages")])
        self.spec = dict(messages=[dict(role="system",content="old"),
                                   dict(role="user",content=json.dumps(data))],temperature=0)

    def test_equal_payload(self):
        for arm in ("trim","keep"):
            new = policy.request(self.spec,arm)
            self.assertEqual(new["messages"][1], self.spec["messages"][1])
            self.assertEqual(new["temperature"], self.spec["temperature"])
            self.assertIn(policy.PLAIN,new["messages"][0]["content"])
            self.assertIn(policy.KEEP if arm=="keep" else policy.TRIM,new["messages"][0]["content"])
        self.assertEqual(self.spec["messages"][0]["content"],"old")

    def test_missing_style(self):
        self.spec["messages"][1]["content"] = self.spec["messages"][1]["content"].replace("short","long")
        with self.assertRaises(ValueError):
            policy.request(self.spec,"trim")

    def test_assignment_reconstruction(self):
        old = scoring.load("focus_pilot")
        self.assertNotEqual(old["version"],scoring.LOCK)
        items = [dict(i=r["i"],assignment=r["assignment"],keep=r["trim"],trim=r["trim"])
                 for r in old["rows"]]
        panel = dict(panel="pilot",version=scoring.LOCK,rows=items)
        result = scoring.report(panel)
        self.assertFalse(result["advance"])
        self.assertEqual(result["comparisons"]["keep"]["trim"]["ci_pp"],[0,0])
        items[0]["assignment"] += 1
        with self.assertRaises(ValueError):
            scoring.align(panel)
