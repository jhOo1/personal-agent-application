"""Synthetic mixed-decision tests for the frozen filtering experiment."""
import json
import unittest

from paired_jobs import binding, base, copy_owner_case, intact_links
from ablate_binding import match_inputs
from blind_count import choose, flatten, signature
from qamc import preference_activation as act
from qamc import feasibility_scope as rule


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

    def test_literal_owner_repair(self):
        spec = '[{"owner":"my sister","kind":"preference","aspect":"color"}]'
        self.assertEqual(copy_owner_case({"query": "My sister needs a gift"}, spec)[0]["owner"],
                         "My sister")
        for query in ("A different person", "My sister or MY SISTER", "My stepsister"):
            with self.assertRaises(ValueError):
                copy_owner_case({"query": query}, spec)

    def test_gate_ablation(self):
        scoped = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        blank = dict(assignment=self.t, decisions=self.project([]))
        partial = dict(assignment=self.t, decisions=self.project([[2, 0]]))
        for n, k, packet, expected in [(0, 0, blank, ("bound", "bound")),
                                        (1, 0, blank, ("scoped", "bound")),
                                        (1, 1, partial, ("scoped", "scoped"))]:
            acts = match_inputs(self.t, dict(scoped=scoped, bound=packet),
                                dict(admitted=3, aspects=n, bound=k))
            self.assertEqual((acts["task_gate"], acts["match_gate"]), expected)

    def test_projection_subsequence(self):
        scoped = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        first, second = self.project([[2, 0], [1, 0]])
        self.assertEqual(first["evidence"], scoped["decisions"][0]["evidence"][:2])
        self.assertEqual(second, scoped["decisions"][1])

    def test_role_blind_alternatives(self):
        scoped = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        bound = dict(assignment=self.t, decisions=self.project([[2, 0]]))
        matched, n = choose({"scoped": scoped, "bound": bound})
        self.assertEqual(n, 2)
        self.assertEqual(signature(flatten(matched)), signature(flatten(bound)))
        self.assertEqual(matched, choose({"scoped": scoped, "bound": bound})[0])
        self.assertEqual(choose({"scoped": scoped, "bound": scoped}), (scoped, 1))
        blank = dict(assignment=self.t, decisions=self.project([]))
        self.assertEqual(choose({"scoped": scoped, "bound": blank}), (blank, 1))

    def test_preserve_constraints(self):
        for edge in self.edges[:3]:
            edge["kind"] = "constraint"
        scoped = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        bound = binding.project(self.t, self.plan, self.edges, {"X", "Y", "Z"}, [[2, 0]])
        self.assertEqual(choose({"scoped": scoped, "bound": bound}), (bound, 1))

    def test_activation_checks_canonical_identifiers(self):
        for value in ('[[2,0]]', '[2,0]', '[{"index":2,"aspect":0}]', '[{"link":2,"aspect":0}]'):
            self.assertEqual(act.activation(self.links, self.aspects, value), (True, 0))
        for value in ('[]', '[[1,9]]', '[[true,0]]', '[{"index":2,"aspect":0,"extra":1}]'):
            self.assertFalse(act.activation(self.links, self.aspects, value)[0])

    def test_activation_is_not_per_record_deletion(self):
        scoped = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        self.assertEqual(len(flatten(act.packet(scoped, True))), 3)
        self.assertEqual(flatten(act.packet(scoped, False)), [])
        self.assertEqual(act.packet(scoped, False)["decisions"], self.project([]))

    def test_damaged_quote_preserves_only_intact_links(self):
        raw = '[{"quote":"has "unescaped" quotes"},' + json.dumps(self.edges[1]) + ']'
        links, bad = base.links([dict(memory_id="X", text="Prefers black.")],
                                self.plan, intact_links(raw))
        self.assertEqual((links, bad), ([self.edges[1]], 1))
        with self.assertRaises(ValueError):
            intact_links('[{"quote": "invalid "text""}]')

    def test_exclusion_only_retains_checked_source_for_its_decision(self):
        self.edges[1]["kind"] = "constraint"
        initial = base.project(self.t, self.plan, self.edges, {"X", "Y", "Z"})
        proposed = rule.shortlist(initial, [dict(memory_id="X", text="Prefers black.")])
        self.assertEqual(len(proposed), 1)
        keep, bad = rule.exclusions(self.t, proposed, json.dumps([
            dict(i=0, owner="my sister", excluded="only silver finishes"),
            dict(i=0, owner="the bank", excluded="silver"),
            dict(i=0, owner="$user", excluded=""),
            dict(i=True, owner="$user", excluded="silver")]))
        self.assertEqual(bad, 3)
        packet = rule.filter_packet(initial, keep)
        self.assertEqual([e["source"] for d, e in flatten(packet)], ["X"])
        self.assertNotIn("silver", json.dumps(packet))
        self.assertEqual(flatten(rule.filter_packet(initial, set())), [])


if __name__ == "__main__":
    unittest.main()
