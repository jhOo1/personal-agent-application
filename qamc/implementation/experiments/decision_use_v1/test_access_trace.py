"""No lexical credit for phrases in the shared draft or spanning fields."""
import json
import unittest

import access_trace as a


def prompt(body):
    return {"messages": [{"content": "Edit with care"}, {"content": json.dumps(body)}]}


class Trace(unittest.TestCase):
    def test_no_fragments(self):
        self.assertEqual(a.grams("Live, ACOUSTIC-folk music", 4), {("live", "acoustic", "folk", "music")})
        self.assertFalse(a.trace(["one two", "three four"], [], "", "one two three four", 4)["available"])

    def test_remove_shared_input(self):
        common = {"assignment": {"query": "Ask for the schedule"}, "draft": "We both enjoy folk."}
        payload = dict(common, private_statement="we both enjoy folk music")
        added, visible = a.additional("check", prompt(common), prompt(payload))
        counts = a.trace(added, visible, common["draft"], "We both enjoy folk music", 4)
        self.assertEqual(counts, dict(available=True, withheld=False, shown=True))
        self.assertFalse(a.trace(["ask for the schedule"], visible, "", "", 4)["available"])

    def test_additive_records(self):
        old = dict(records={"a": "music"})
        new = dict(records={"b": "concert", "a": "music"})
        self.assertEqual(a.additional("personal", prompt(old), prompt(new))[0], ["concert"])
        new["records"]["a"] = "changed"
        with self.assertRaises(ValueError):
            a.additional("personal", prompt(old), prompt(new))

    def test_unmatched(self):
        with self.assertRaises(ValueError):
            a.additional("check", prompt(dict(draft="a")), prompt(dict(draft="b", private_statement="x")))

    def test_empty_pair(self):
        self.assertEqual(a.trace([], [], "a b c d", "a b c d", 4),
                         dict(available=False, withheld=False, shown=False))
