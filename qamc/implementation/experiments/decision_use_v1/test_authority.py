import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import decision_authority as r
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
