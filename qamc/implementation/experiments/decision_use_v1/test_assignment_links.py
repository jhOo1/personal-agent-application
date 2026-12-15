"""Test the pairing switch without a model client or a private ledger."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import assignment_links as links
from support_results import load
import speaker_results


class TestAssignmentSwitch(unittest.TestCase):
    def setUp(self):
        self.allowed = {"choice":{"preference","constraint"}, "fit":{"constraint"}}
        self.example = dict(assignment=dict(query="Which options?"),
                            decisions=[dict(index=j,kind=kind,anchor=str(j),evidence=[
                                dict(source=str(j),kind="constraint",evidence="text "+str(j),use="require")])
                                for j,kind in enumerate(("choice","fit"))])

    def test_only_explicit_links_change(self):
        original = deepcopy(self.example)
        linked,flat = links.conditions(self.example)
        self.assertEqual({**linked,"links":[]},flat)
        self.assertEqual(len(linked["links"]),2)
        self.assertEqual(links.restored(flat),{})
        self.assertEqual(self.example,original)
        self.assertTrue(links.audit(self.example,self.allowed)["distinct_source_swap"])

    def test_repeated_evidence(self):
        first,second = self.example["decisions"]
        first["evidence"] *= 2
        second["evidence"] = first["evidence"]
        linked,_ = links.conditions(self.example)
        self.assertEqual(sum(links.restored(linked).values()),4)
        self.assertFalse(links.audit(self.example,self.allowed)["swappable"])

    def test_empty(self):
        for d in self.example["decisions"]:
            d["evidence"] = []
        self.assertEqual(links.conditions(self.example),(self.example,self.example))
        self.assertFalse(links.audit(self.example,self.allowed)["visible"])

    def test_incompatible_roles(self):
        self.example["decisions"][0]["evidence"][0]["kind"]="preference"
        stats=links.audit(self.example,self.allowed)
        self.assertTrue(stats["two_each"])
        self.assertFalse(stats["swappable"])

    def test_unsupported_fields(self):
        self.example["decisions"][0]["evidence"][0]["additional_instruction"]="retain me"
        with self.assertRaises(ValueError):
            links.conditions(self.example)

    def test_speaker_evaluation(self):
        self.assertEqual(speaker_results.report(load("speaker")),load("speaker_stats"))


if __name__=="__main__":
    unittest.main()
