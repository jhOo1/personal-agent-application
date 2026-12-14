"""The two control prompts must not introduce any fresh writer evidence."""
import json
import unittest

from feasibility_controls import all_constraints, direct_parse, rule


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Pick a venue for Dana.")
        self.primary = dict(source="m", evidence="Needs a lift", kind="constraint")
        self.taste = dict(source="n", evidence="Likes jazz", kind="preference")
        self.scoped = dict(assignment=self.task,
                           decisions=[dict(index=0, anchor="Dana", evidence=[self.primary, self.taste])])
        self.items = rule.shortlist(self.scoped, [dict(memory_id="m", text=self.primary["evidence"])])

    def test_direct_confined(self):
        checked, dropped = direct_parse(self.task, self.items, json.dumps([
            dict(i=0, owner="Dana", reason="Never send this token to the writer"),
            dict(i=0, owner="Alex", reason="absent"),
            dict(i=0, owner="Dana", reason=""),
            dict(i=50, owner="Dana", reason="out of bounds")]))
        self.assertEqual(dropped, 3)
        sent = rule.filter_packet(self.scoped, checked)
        self.assertEqual(sent["decisions"][0]["evidence"], [self.primary])
        self.assertNotIn("Never send", json.dumps(sent))

    def test_types_only(self):
        packet = all_constraints(self.scoped, self.items)
        self.assertEqual(packet["decisions"][0]["evidence"], [self.primary])
        self.assertEqual(self.scoped["decisions"][0]["evidence"], [self.primary, self.taste])


if __name__ == "__main__":
    unittest.main()
