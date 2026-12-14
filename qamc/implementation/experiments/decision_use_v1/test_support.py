import unittest
from run import policy
from qamc import optional_support


class SupportTests(unittest.TestCase):
    def test_requires_authority_source_and_correct_decision(self):
        records = [dict(memory_id="a", text="I enjoy local markets")]
        proposal = dict(id="a", d=0, kind="preference", quote="I enjoy local markets")
        decisions = [dict(index=0, kind="fit", anchor="Propose"),
                     dict(index=1, kind="independent", anchor="compare")]
        base = policy.project(dict(query="Propose and compare"), decisions, [], set())
        candidates = [proposal, proposal, dict(proposal, quote="invented"), dict(proposal, d=1),
                      dict(proposal, kind="constraint")]
        self.assertEqual(optional_support.project(base, records, candidates, False), base)
        self.assertEqual(optional_support.project(base, [], candidates, True), base)
        output = optional_support.project(base, records, candidates, True)
        edges = output["decisions"][0]["evidence"]
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]["use"], optional_support.USE)
        self.assertEqual(edges[0]["evidence"], records[0]["text"])
        self.assertEqual(output["decisions"][1]["evidence"], [])
        self.assertEqual(base["decisions"][0]["evidence"], [])


if __name__ == "__main__":
    unittest.main()
