import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import proposal_use as use
from qamc.source_exception import retain, sources


def edge(label, kind="preference"):
    return dict(source=label, kind=kind, evidence="private " + label)


class CandidateTransfer(unittest.TestCase):
    def setUp(self):
        self.view = dict(assignment=dict(query="Arrange food and drinks"), decisions=[
            dict(anchor="food", evidence=[edge("x"), edge("y"), edge("a"), edge("b")]),
            dict(anchor="drinks", evidence=[edge("x"), edge("a", "constraint"), edge("b", "situation")])])
        self.spec = use.inquiry(self.view, "personal")
        self.offer = use.parse(self.spec, '["Rice", "Corn"]')

    def test_protected(self):
        self.assertEqual(use.targets(self.view), ({"x", "y"}, ["food"]))
        self.assertEqual(sources(self.spec[1]), {"x", "y", "a", "b"})
        reduced = use.inquiry(self.view, "neutral")
        self.assertEqual(sources(reduced[1]), {"a", "b"})
        self.assertEqual(use.inquiry(self.view, "personal"), self.spec)

    def test_same_outgoing_payload_for_same_ideas(self):
        neutral = use.parse(use.inquiry(self.view, "neutral"), '["Rice", "Corn"]')
        p = use.project("Write", self.view, "personal", self.offer)
        self.assertEqual(p, use.project("Write", self.view, "neutral", neutral))
        self.assertEqual(sources(p[1]), {"a", "b"})
        self.assertNotIn("private x", str(p))
        self.assertNotIn("private y", str(p))
        self.assertEqual(p[1]["ideas"], ["Rice", "Corn"])

    def test_revoke_source_or_change_task(self):
        smaller = retain(self.view, {"x", "a", "b"})
        self.assertEqual(use.project("Write", smaller, "personal", self.offer), ("Write", smaller))
        updated = dict(self.view, assignment=dict(query="New task"))
        for view, mode in ((updated, "personal"), (self.view, "neutral")):
            self.assertEqual(use.project("Write", view, mode, self.offer),
                             use.project("Write", view, "withdraw"))

    def test_invalid_search(self):
        for bad in ('["foo"]', '["a", "A "]', '["a", 2]', '["","a"]',
                    '["a", "b", "c"]', '["a", "' + "b"*141 + '"]'):
            with self.assertRaises(ValueError):
                use.parse(self.spec, bad)
