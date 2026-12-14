"""Synthetic checks and optional full, offline verification of the two archives."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import replay as r
else:
    import replay as r


PRIVATE = None


class Controls(unittest.TestCase):
    def setUp(self):
        self.task = {"query": "Example", "facts": [], "current_context": ""}
        self.plan = {"example": True}
        sources = [{"memory_id": "M1", "text": "example"}]
        self.packets = dict(compiled=(sources, {"example": "M1"}), records=(sources, {}))
        self.wires = {name: r.ev.controlled(self.task, self.plan, p) for name, p in self.packets.items()}

    def check(self):
        r.check_controls(self.wires, self.task, self.plan, self.packets)

    def test_shared_writer(self):
        self.check()
        self.assertNotEqual(self.wires["compiled"], self.wires["records"])
        self.wires["records"]["max_tokens"] = 16384
        with self.assertRaises(AssertionError):
            self.check()

    def test_different_plan(self):
        self.wires["records"] = r.ev.controlled(self.task, None, self.packets["records"])
        with self.assertRaises(AssertionError):
            self.check()

    def test_different_sources(self):
        self.packets["records"] = ([], {})
        self.wires["records"] = r.ev.controlled(self.task, self.plan, self.packets["records"])
        with self.assertRaises(AssertionError):
            self.check()

    def test_no_matching_by_answer_or_grade_alone(self):
        result = dict(input="raw", request="writer", answer="answer",
                      grade_request={"j": "grader"}, grade={"j": [1, 1]})
        names = ["drive", "compiled"]
        cells = {k: deepcopy(result) for k in names + ["records"]}
        old = {k: dict(answer="answer") for k in names}
        self.assertEqual(r._verify(old, cells), names)
        for key in ("input", "request", "answer", "grade_request", "grade"):
            modified = deepcopy(cells)
            modified["records"][key] = "different"
            with self.subTest(key=key), self.assertRaises(AssertionError):
                r._verify(old, modified)

    def test_manifest(self):
        m = r.read_manifest()
        self.assertEqual([v["row"] for v in m["pending"]], list(r.EXPECTED))
        for key in ("request", "input"):
            self.assertEqual(len({v[key] for v in m["pending"]}), 8)
            for v in m["pending"]:
                self.assertRegex(v[key], r"^[0-9a-f]{64}$")
        self.assertEqual(sum(v["positions"] for v in m["pending"]), 57)

    def test_pin_rejection(self):
        with patch.object(Path, "read_bytes", return_value=b"wrong bytes"):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                r.prepare(Path("."))


class OriginalReceipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if PRIVATE is None:
            raise unittest.SkipTest("pass --private PATH to verify the original receipts")
        cls.archive, cls.rows, cls.jobs = r.prepare(PRIVATE)

    def test_old_grades_and_missing_bounds(self):
        report = r.summarize(self.rows)
        self.assertEqual(report["reused_records"], 39)
        self.assertEqual(report["identical_inputs"], dict(compiled_prior=17, compiled_records=26, prior_records=28))
        self.assertEqual([report["compiled_vs"][j]["records"]["net_bounds"] for j in r.JUDGES],
                         [[-6, 2], [-8, 0]])
        for judge, values in zip(r.JUDGES, [((201, 25), (213, 28), (204, 25)),
                                           ((205, 28), (221, 35), (207, 29))]):
            for arm, expected in zip(r.ARMS, values):
                stats = report["matched"][judge][arm]
                self.assertEqual((stats["rows"], stats["positions"]), (39, 226))
                self.assertEqual((stats["micro_hits"], stats["macro_hits"]), expected)

    def test_pending_requests(self):
        self.assertEqual(tuple(self.jobs), r.EXPECTED)
        for i, args in self.jobs.items():
            self.assertEqual(r.digest(args), self.rows[i]["records"]["request"])
            self.assertEqual(json.loads(args["messages"][1]["content"])["uses"], {})
            self.assertIsNone(self.archive.lookup(args))
            self.assertIsNone(r.parse_grade(self.archive, i, None))
        sources = Counter(tuple(row["reused_from"]) for row in self.rows.values())
        self.assertEqual(sources, {("drive", "compiled"): 17, ("drive",): 11, ("full", "compiled"): 7,
                                   ("compiled",): 2, ("full", "both"): 1, ("both",): 1, (): 8})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--private", type=Path)
    options, rest = parser.parse_known_args()
    PRIVATE = options.private
    sys.addaudithook(r._read_only)
    unittest.main(argv=[sys.argv[0], *rest])
