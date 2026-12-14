import unittest
import paired_jobs
from qamc import preference_priority as priority


class Priority(unittest.TestCase):
    def test_order(self):
        for action in priority.source_exception.EMPTY:
            self.assertTrue(priority.should_read(action, "BCA", 1))
            self.assertFalse(priority.should_read(action, "BAC", 1))
            self.assertTrue(priority.should_read(action, "BAC", 1, "first"))
            self.assertFalse(priority.should_read(action, None, 1))
            self.assertFalse(priority.should_read(action, "ABC", 1))
            self.assertTrue(priority.should_read(action, None, 1, "all"))
        with self.assertRaises(ValueError):
            priority.should_read("NATIVE_EMPTY", "BBA", 1)

    def test_skip_expensive_reader(self):
        for status, order, n in (("KEEP","BCA",1),("NATIVE_EMPTY","BCA",2),("NATIVE_EMPTY","BAC",1)):
            self.assertIsNone(priority.replacement(status, order, [{}]*n, lambda:self.fail("Unneeded read")))

    def test_link_still_required(self):
        a = "NATIVE_EMPTY", "BCA", [dict(memory_id="u", text="I like jazz")]
        self.assertIsNone(priority.replacement(*a, lambda:dict(decisions=[])))
        pkt = dict(assignment={"query":"A concert?"},
                   decisions=[dict(evidence=[dict(source="u",evidence="jazz")])])
        self.assertEqual(priority.replacement(*a, lambda:pkt),pkt)
        pkt["decisions"][0]["evidence"][0]["source"] = "v"
        with self.assertRaises(ValueError):
            priority.replacement(*a, lambda:pkt)
