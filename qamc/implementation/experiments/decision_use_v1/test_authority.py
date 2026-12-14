import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import decision_authority as r
from qamc import local_effect
from qamc import assignment_scope
from qamc import decision_target
from qamc import soft_scope
from authority_results import validate, baseline


def example():
    msg = "I need A because A is faster"
    sources = [dict(memory_id="s", text=msg)]
    edges = [dict(source="s", evidence=span, kind=k, use=u)
             for span, k, u in [("I need A", "constraint", "require"),
                                ("A", "preference", "rank"),
                                ("A is faster", "view", "attribute")]]
    view = dict(assignment=dict(query="Pick for me"), decisions=[
        dict(index=0, kind="choice", anchor="Pick", evidence=edges),
        dict(index=1, kind="independent", anchor="me", evidence=[])])
    return view, sources


def mark(i, keep=True, name="$user"):
    return dict(i=i, keep=keep, owner=name, reason="never copy this text")


class EdgeReview(unittest.TestCase):
    def test_per_use_and_order(self):
        view, sources = example()
        old = json.dumps(view)
        links = r.shortlist(view, sources)
        self.assertEqual([x["i"] for x in links], [0, 1])
        self.assertEqual(r.inquiry(view, links, "independent")[1], r.inquiry(view, links, "direct")[1])
        flags = r.parse(view, json.dumps([mark(1, False), mark(0, True, "me")]))
        out = r.project(view, flags)
        self.assertEqual(flags, [True, False])
        self.assertEqual(out["decisions"][0]["evidence"], view["decisions"][0]["evidence"][:2])
        self.assertEqual(out["decisions"][1], view["decisions"][1])
        self.assertEqual(json.dumps(view), old)
        self.assertNotIn("never copy", json.dumps(out))
        self.assertEqual(view, r.project(view, [True, True]))

    def test_reject_ambiguous(self):
        view, _ = example()
        for pair in ([mark(0)], [mark(0), mark(0)], [mark(0), mark(2)],
                     [mark(False), mark(1)], [mark(0, 1), mark(1)], [mark(0, True, "A"), mark(1)]):
            with self.assertRaises(ValueError):
                r.parse(view, json.dumps(pair))
        with self.assertRaises(ValueError):
            r.project(view, [True])
        with self.assertRaises(ValueError):
            r.shortlist(view, [dict(memory_id="s", text="unrelated")])

    def test_closed_edges(self):
        view, _ = example()
        out = r.project(view, [False, False])
        self.assertFalse(r.shortlist(out, []))
        self.assertEqual(r.project(out, []), out)
        self.assertEqual(out["decisions"][0]["evidence"][0]["kind"], "preference")

    def test_matched_control(self):
        row = dict(kinds=["constraint"], masks=dict(repeat=[True], direct=[True], independent=[False]),
                   scores=dict(repeat=3, direct=3, independent=2))
        self.assertTrue(validate(row))
        row["scores"]["direct"] = 2
        with self.assertRaises(ValueError):
            validate(row)
        row["scores"] = {}
        with self.assertRaises(ValueError):
            validate(row)
        row["masks"]["independent"] = [True]
        self.assertFalse(validate(row))

    def test_census(self):
        self.assertEqual([len(x) for x in baseline()], [500, 199, 500, 52, 500, 52])

    def test_collocated_tastes(self):
        view, _ = example()
        edges = view["decisions"][0]["evidence"]
        edges.append(dict(edges[1]))
        self.assertFalse(soft_scope.interventions(view))
        edges.append(dict(edges[1], source="another"))
        arms = soft_scope.interventions(view)
        self.assertEqual(arms["repeat"], view)
        self.assertEqual(arms["one"]["decisions"][0]["evidence"], edges[:-1])
        self.assertEqual(arms["none"]["decisions"][0]["evidence"], [edges[0], edges[2]])
        self.assertEqual(len(arms["count"]["decisions"][0]["evidence"]), 2)
        self.assertEqual(arms["count"], soft_scope.interventions(view)["count"])

    def test_assignment_independent_of_memory(self):
        task = dict(query="Choose a snack", current_context="", facts=[], scores=[1], sources=["x"])
        direct, swap = (assignment_scope.inquiry(task, r) for r in ("direct", "swap"))
        self.assertEqual(direct[1], swap[1])
        self.assertEqual(set(direct[1]), {"query", "current_context", "facts"})
        self.assertNotIn("sources", direct[1])
        flags = assignment_scope.parse(json.dumps(dict(choice="yes", stance="no", reason="private")))
        self.assertEqual(assignment_scope.route(flags, True), "omit")
        self.assertEqual(assignment_scope.route(flags, False), "repeat")
        self.assertEqual(assignment_scope.route(flags, False, common_prompt=True), "generic")
        self.assertEqual(assignment_scope.route(dict(choice="open"), False), "local")
        for raw in ("[]", "{}", '{"choice":"yes","stance":"maybe","reason":"x"}'):
            with self.assertRaises(ValueError):
                assignment_scope.parse(raw)

    def test_effect_control(self):
        view, _ = example()
        expected = json.dumps(view)
        arms = local_effect.intervene("instruction", view, True)
        self.assertEqual(arms["generic"][0], arms["local"][0])
        self.assertEqual(arms["omit"][0], arms["local"][0])
        self.assertEqual(arms["generic"][1], arms["repeat"][1])
        old = view["decisions"][0]["evidence"]
        local = arms["local"][1]["decisions"][0]["evidence"]
        self.assertEqual(local[:2], old[:2])
        self.assertNotEqual(local[2], old[2])
        self.assertEqual(dict(local[2], use=old[2]["use"]), old[2])
        self.assertEqual(arms["omit"][1]["decisions"][0]["evidence"], old[:2])
        self.assertEqual(expected, json.dumps(view))
        self.assertEqual(local_effect.intervene("instruction", arms["omit"][1], True), {})
        other = local_effect.intervene("instruction", arms["omit"][1], False)
        self.assertNotEqual(other["local"][1], arms["omit"][1])
        self.assertEqual(other["omit"][1]["decisions"][0]["evidence"], old[1:2])

    def test_voice_has_stricter_default_than_a_participant_context(self):
        view, _ = example()
        flags = dict(choice="yes", stance="open")
        self.assertEqual(decision_target.route(flags, "voice"), "omit")
        self.assertEqual(decision_target.route(flags, "restriction"), "repeat")
        view["decisions"][0]["kind"] = "personal"
        self.assertEqual(decision_target.target(view, True), "context")
        self.assertEqual(decision_target.compile_input("x", view, True, flags), ("x", view))
        view["decisions"][0]["kind"] = "voice"
        self.assertEqual(decision_target.target(view, True), "voice")
        _, out = decision_target.compile_input("x", view, True, flags)
        self.assertNotIn("view", [e["kind"] for e in out["decisions"][0]["evidence"]])
        self.assertEqual(decision_target.compile_input("x", out, True, {}), ("x", out))
        with self.assertRaises(ValueError):
            decision_target.target(view, False)
