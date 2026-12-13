"""Synthetic tests. Add --root PATH to run the pinned offline validation checks."""
import argparse
from collections import Counter
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if __package__:
    from . import native
else:
    import native

ROOT = None


class Actions(unittest.TestCase):
    def test_multiset_and_case(self):
        line = 'GetCafe(TIME="  EARLY   morning ", City="Straße")'
        same = "GetCAFE(city='STRASSE', time='early morning')"
        key = ("getcafe", (("city", "strasse"), ("time", "early morning")))
        expected = Counter({key: 2, ("getbus", ()): 1})
        for parse in (native.canonical_calls, native.normalized_calls):
            self.assertEqual(parse([line, "GetBus()", same]), expected)
            self.assertEqual(parse([]), Counter())
            self.assertNotEqual(parse([same]), parse([same, line]))
            self.assertNotEqual(parse([same]), parse([same.replace("GetCAFE", "GetBus")]))

    def test_only_empty_arguments(self):
        messy = r"""GetFood(, , meal='a, ,b', , extra="it\", ,()",, end='',, )"""
        clean = r"""GetFood(meal='a, ,b', extra="it\", ,()", end='')"""
        with self.assertRaises(ValueError):
            native.canonical_calls([messy])
        self.assertEqual(native.normalized_calls([messy]), native.normalized_calls([clean]))
        self.assertEqual(native.normalized_calls(["GetFood(, ,)"]), Counter({("getfood", ()): 1}))
        self.assertNotEqual(native.normalized_calls([messy]),
                            native.normalized_calls([clean.replace("a, ,b", "a,b")]))

    def test_no_other_repairs_or_execution(self):
        bad = ["GetFood('meal')", 'GetFood(x="a", X="b")', "GetFood(**kw)",
               'GetFood(x=1)', 'GetFood(x=True)', 'GetFood(x=b"text")', 'GetFood(x=f"text")',
               'GetFood(x=unknown())', 'module.GetFood()', 'getFood()', 'GetFood1()',
               'GetFood(x="abc)', 'GetFood(x="a" y="b")', '(,GetFood())', 'GetFood() or GetBus()',
               'GetBus(); GetFood()', 'GetFood(x=__import__("os").getcwd())']
        for parse in (native.canonical_calls, native.normalized_calls):
            for line in bad:
                with self.subTest(parse=parse.__name__, line=line), self.assertRaises(ValueError):
                    parse([line])

    def test_bad_dimensions(self):
        with self.assertRaises(ValueError):
            native.native_rows(Path("."), [[]], [])
        with self.assertRaises(TypeError):
            native.native_rows(Path("."), [[]], ["GetBus()"])

    def test_pin_failure_before_loading(self):
        with patch.object(Path, "read_bytes", return_value=b"wrong bytes"):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                native.native_rows(Path("."), [[]], [[]])

    def test_author_exception_is_local(self):
        def parsed(rows):
            if rows[0].pred_api_calls:
                raise IndexError("do not propagate calls")
            return [[]], [[]], ["row"], [True]

        class Score:
            def __init__(self, **kwargs):
                pass

            def get_metrics(self):
                return {}, {"em_scores": [1], "f1_scores": [1.0]}

        original = dict(get_api_data=parsed, Evaluation=Score)
        taps = dict(postprocess_preds=lambda p: p, Evaluation=Score,
                    get_api_data=lambda *args: ([[]], [[]], ["row"], [True]))
        with patch.object(native, "_authors", return_value=(original, taps)):
            a, b = native.native_rows(Path("."), [[], []], [["GetBus()"], []])
        self.assertIsNone(a["nlsi_exact"])
        self.assertIsNone(a["nlsi_f1"])
        self.assertEqual(a["nlsi_error"], "parse:IndexError")
        self.assertIsNone(a["taps_error"])
        self.assertEqual(a["taps_exact"], 1)
        self.assertIsNone(b["nlsi_error"])
        self.assertEqual(b["nlsi_exact"], 0)
        self.assertEqual(b["nlsi_f1"], 1.0)


class PinnedScores(unittest.TestCase):
    def setUp(self):
        if ROOT is None:
            self.skipTest("supply --root PATH for the validation fixtures")

    def test_self_scores(self):
        result = native.self_check(ROOT)
        self.assertEqual((result["rows"], result["strict_parsed"], result["normalized_parsed"]),
                         (251, 239, 251))
        self.assertEqual((result["nlsi_exact"], result["taps_exact"]), (236, 247))

    def test_repeats_and_absent_predictions(self):
        line = 'GetFood(menu="lunch")'
        repeated, absent = native.native_rows(ROOT, [[line], [line]], [[line, line], []])
        self.assertEqual((repeated["nlsi_exact"], repeated["taps_exact"]), (0, 1))
        for label in ("nlsi", "taps"):
            self.assertTrue(repeated[label + "_call_count_diff"])
            self.assertIsNone(absent[label + "_error"])
            self.assertEqual((absent[label + "_exact"], absent[label + "_f1"]), (0, 0.0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--root", type=Path)
    args, rest = parser.parse_known_args()
    ROOT = args.root
    unittest.main(argv=[sys.argv[0], *rest])
