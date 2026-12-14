"""Synthetic mixed-decision tests for the frozen filtering experiment."""
import json
import unittest

from paired_jobs import binding, base


class TestBinding(unittest.TestCase):
    def setUp(self):
        self.t = {"query": "Pick a model for my sister and compare all battery lives."}
        self.plan = base.plan(self.t, json.dumps([
            dict(kind="choice", anchor="Pick a model"),
            dict(kind="independent", anchor="compare all battery lives")]))
        self.edges = [
            dict(d=1, id="X", kind="preference", quote="Prefers black."),
            dict(d=0, id="X", kind="preference", quote="Prefers black."),
            dict(d=0, id="Y", kind="preference", quote="My sister likes blue."),
            dict(d=0, id="Z", kind="situation", quote="I own a red cover.")]
        self.aspects = binding.slots(self.t, json.dumps([
            dict(owner="my sister", kind="preference", aspect="color")]))
        self.links = binding.candidates(self.plan, self.edges, self.aspects)

    def project(self, matches, visible=("X", "Y", "Z")):
        pairs, _ = binding.bind(self.links, self.aspects, json.dumps(matches))
        return binding.project(self.t, self.plan, self.edges, set(visible), pairs)["decisions"]

    def test_preserve_independent_comparison_and_owner(self):
        self.assertEqual([e["index"] for e in self.links], [1, 2])
        first, second = self.project([[2, 0]])
        self.assertEqual([e["source"] for e in first["evidence"]], ["Y"])
        self.assertEqual(second["evidence"], [])
        self.assertEqual(second["anchor"], "compare all battery lives")

    def test_revocation(self):
        result = self.project([[2, 0]], ("X", "Z"))
        self.assertEqual(result, self.project([]))
        self.assertNotIn("blue", json.dumps(result))

    def test_invalid_match_is_local(self):
        pairs, rejected = binding.bind(self.links, self.aspects,
                                      '[[0,0],[2,0],[2,0],[2,-1],[true,0],[3,0],[1,9]]')
        self.assertEqual(pairs, [[2, 0]])
        self.assertEqual(rejected, 5)

    def test_no_free_invention(self):
        for owner in ("manager", "", None):
            spec = dict(owner=owner, kind="preference", aspect="color")
            with self.assertRaises(ValueError):
                binding.slots(self.t, json.dumps([spec]))

    def test_no_compatible_aspect(self):
        self.assertEqual(binding.candidates(self.plan, self.edges, []), [])
        roles = binding.slots(self.t, '[{"owner":"$user","kind":"style","aspect":"register"}]')
        self.assertEqual(binding.candidates(self.plan, self.edges, roles), [])

    def test_projection_subsequence(self):
        scoped = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        first, second = self.project([[2, 0], [1, 0]])
        self.assertEqual(first["evidence"], scoped["decisions"][0]["evidence"][:2])
        self.assertEqual(second, scoped["decisions"][1])


if __name__ == "__main__":
    unittest.main()
