import copy
import unittest

import paired_jobs  # bootstrap source imports
from qamc import preference_mandate as policy


class MandateTests(unittest.TestCase):
    def setUp(self):
        a = dict(kind="preference", source="a", evidence="red", use="rank")
        b = dict(a, source="b", evidence="beige")
        c = dict(a, kind="constraint", source="c", evidence="no silk", use="require")
        self.view = {"decisions": [{"index": 0, "evidence": [a, b, c]},
                                   {"index": 1, "evidence": [a, c]}]}
        self.a, self.b, self.c = a, b, c

    def test_anchored_projection(self):
        before = copy.deepcopy(self.view)
        denied = policy.project(self.view, False)
        self.assertEqual([d["evidence"] for d in denied["decisions"]], [[self.c], [self.a, self.c]])
        self.assertEqual(policy.project(denied, False), denied)
        self.assertEqual(policy.project(self.view, True), before)
        self.assertEqual(before, self.view)

    def test_sparse(self):
        filtered = policy.project(self.view, False)
        self.assertFalse(policy.needs_review(filtered))
        self.assertTrue(policy.needs_review(filtered, dense=False))
        broad = policy.project(filtered, False, dense=False)
        self.assertFalse(policy.needs_review(broad, dense=False))
        self.assertEqual(broad["decisions"][1]["evidence"], [self.c])

    def test_robust_boolean(self):
        self.assertFalse(policy.parse('{"reason":"objective metric","permit":false}'))
        for x in ('[]', '{}', '{"reason":"r","permit":1}', '{"reason":"","permit":true}'):
            with self.assertRaises(ValueError):
                policy.parse(x)
        with self.assertRaises(ValueError):
            policy.project(self.view, "no")

    def test_visible_input(self):
        t = dict(query="Compare prices", current_context="", facts=["a"], sources=["secret"],
                 intent_type="private", score=1, benchmark="key")
        for reader in policy.READERS:
            instruction, packet = policy.inquiry(t, reader)
            self.assertEqual(set(packet), {"query","facts","current_context"})
            self.assertNotIn("secret", instruction)
