"""The evidence decision, scoped editor and paired statistical unit can be tested offline."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "src")]
import editor_access_results as a
from qamc import draft_link, editor_scope, independent_check


class EditorInputs(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Compare my favorite cafes")
        self.view = dict(assignment=self.task, decisions=[
            dict(index=0, kind="personal", anchor="my favorite cafes", evidence=[])])
        self.records = [dict(memory_id="a", text="I believe quiet means quality."),
                        dict(memory_id="b", text="Foam is a cafe."),
                        dict(memory_id="c", text="My other cafe is Rain.")]
        self.props = [dict(d=0, kind="situation", id=k) for k in ("b", "c")]
        self.claim = dict(anchor="Compare", source="a", quote="quiet means quality", test="measurement")
        self.draft = "I would pick the quieter place."
        self.repair = [("quieter place", "identify", ["b", "c"])]

    def test_belief_withheld(self):
        args = self.view, self.records, self.draft, [], self.claim
        self.assertIsNone(editor_scope.edit(*args))
        self.assertIsNone(editor_scope.edit(*args, authorized=1))
        _, body = editor_scope.edit(*args, authorized=True)
        self.assertEqual(body, dict(assignment=self.task, draft=self.draft,
                                    focus=self.task["query"], check=independent_check.GENERAL))
        reversed_view = [dict(memory_id="a", text="I think quiet signals poor quality.")]
        opposite = dict(self.claim, quote="quiet signals poor quality", test="interpretation")
        result = editor_scope.edit(self.view, reversed_view, self.draft, [], opposite, authorized=True)
        self.assertEqual(result[1], body)
        self.assertIsNone(editor_scope.edit(self.view, self.records[1:], self.draft,
                                            [], self.claim, authorized=True))
        with self.assertRaises(ValueError):
            editor_scope.edit(self.view, self.records, self.draft, [], opposite, authorized=True)

    def test_reopen_and_retract(self):
        args = self.view, self.records, self.draft, self.props, self.claim
        self.assertIsNone(editor_scope.edit(*args, authorized=True))
        self.assertIsNone(editor_scope.edit(*args, corrections=self.repair, witness={"c"}))
        req = editor_scope.edit(*args, corrections=self.repair, witness={"b", "c"})
        self.assertEqual(req, draft_link.project(*args[:3], self.repair, "flat"))
        self.assertEqual(set(req[1]["records"]), {"b", "c"})
        self.assertNotIn("links", req[1])
        self.assertNotIn("quiet means quality", str(req))
        self.assertIsNone(editor_scope.edit(*args, corrections=[], witness={"b", "c"}))
        with self.assertRaises(ValueError):
            editor_scope.edit(*args, corrections=[("absent text", "complete", ["b", "c"])],
                              witness={"b", "c"})


def fixture():
    _, _, draft, records, _, active = a.select(a.load("router_audit"))
    rows = {}
    for k, path in active.items():
        i, j = map(int, k.split("-"))
        n = 4 if path == "check" else 2 + int(bool(records[k]["info"]["extra"]))
        labels = ("draft", *a.ARMS[path])
        rows[k] = dict(path=path, unique=n, groups=dict.fromkeys(labels, 0),
                       scores=dict.fromkeys(labels, draft[i][j]))
    return dict(version=a.LOCK, rows=rows)


class Readout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.noop = fixture()

    def test_identity(self):
        x = a.report(self.noop, False)
        self.assertEqual(len(x["counts"]), 15)
        self.assertTrue(all(r["passes"] == [200, 179, 93] for r in x["counts"].values()))
        self.assertEqual(x["interaction"]["mean"], 0)
        self.assertEqual(x["interaction"]["flip"]["p_two_sided"], 1)
        self.assertEqual(x["distinct_new_answers"], 0)

    def test_perturb_one_check(self):
        data = deepcopy(self.noop)
        k = next(k for k, r in data["rows"].items() if r["path"] == "check" and int(k[:3]) < 200)
        data["rows"][k]["groups"]["visible"] = 1
        data["rows"][k]["scores"]["visible"] = 3
        out = a.report(data, False)
        self.assertEqual(out["comparisons"]["withhold"]["gained"], [int(k[:3])])
        self.assertEqual(out["comparisons"]["focus_visible"]["mean"], 0.1667)
        self.assertEqual(out["interaction"]["by_task"], {str(int(k[:3])): -1})
        self.assertEqual(out["counts"]["flat_visible"]["passes"][0], 199)
        self.assertEqual(out["distinct_new_answers"], 1)

    def test_restore_one_omission(self):
        data = deepcopy(self.noop)
        k = next(k for k, r in data["rows"].items() if int(k[:3]) >= 400 and
                 r["unique"] == 3 and r["scores"]["draft"] < 3)
        for tag in ("flat", "bound"):
            data["rows"][k]["scores"][tag] = 3
            data["rows"][k]["groups"][tag] = 1
        out = a.report(data, False)
        self.assertEqual(out["comparisons"]["restore"]["mean"], 0.3333)
        self.assertEqual(out["comparisons"]["passages"]["mean"], 0)
        self.assertEqual(out["counts"]["personal_only"]["passes"][-1], 94)
        self.assertEqual(out["counts"]["check_only"]["passes"][-1], 93)

    def test_convolution(self):
        t = dict(enumerate([a.TRACKS[i] for i in [0, 2, 0, 1, 0, 1, 2]]))
        g = [1, 1, 2, 3, 4, 4, 5]
        d = dict(enumerate([1, 1, -1, 1, 1, -1, 1]))
        p = a.flip(t, g, d)
        nets = [3, -1, 1, 0, 2]
        expected = [abs(sum(x*y for x, y in zip(nets, signs))) >= abs(sum(nets))
                    for signs in product((-1, 1), repeat=len(nets))]
        self.assertEqual(p["net_histories"], 4)
        self.assertEqual(p["p_two_sided"], sum(expected)/len(expected))
        self.assertEqual(p["p_two_sided"], a.flip(t, g, {k: -v for k,v in d.items()})["p_two_sided"])

    def test_invalid(self):
        for fault in ("coverage", "extra", "alias", "path", "scale", "group", "omission", "grade"):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                data = deepcopy(self.noop)
                row = next(r for r in data["rows"].values() if r["unique"] == 2)
                if fault == "coverage":
                    data["rows"].popitem()
                elif fault == "extra":
                    row["groups"]["visible"] = 0
                elif fault == "alias":
                    row["groups"]["flat"] = 1
                elif fault == "path":
                    row["path"] = "check"
                elif fault == "scale":
                    row["scores"]["bound"] = True
                elif fault == "group":
                    row["groups"]["bound"] = 2
                elif fault == "omission":
                    row["scores"].pop("existing")
                else:
                    row["scores"]["bound"] = row["scores"]["draft"] % 3 + 1
                a.report(data, False)


if __name__ == "__main__":
    unittest.main()
