import unittest

import comparators as compare
from support_results import load


class Comparators(unittest.TestCase):
    def test_align_all_deliveries_and_no_waivers(self):
        rows = compare.validate(load("letter_panel"))
        summary = compare.correspondence(rows)["des2gen"]
        self.assertEqual((summary["original"]["passed"],summary["final"]["passed"]),(521,676))
        self.assertEqual(summary["wins"]-summary["losses"],155)
        self.assertEqual(compare.decode("10000","100004")[0],0)
        self.assertEqual(compare.decode("10000","100015")[0],0)
        i = rows[9]
        i["original"][0] = 1-i["original"][0]
        with self.assertRaises(ValueError):
            compare.correspondence(rows)

    def test_release_order_only_on_replicated_splits(self):
        rerun = compare.source("des2gen_split")["rerun"]
        self.assertEqual(set(rerun),{"explicit_preference/single","implicit_preference/multi"})
        ref = {split.replace("_preference/","-")+f"-{i:03d}":(n,m,a)
               for split,records in rerun.items() for i,n,m,a in records}
        rows = compare.priority.complete.reconstruct(load("profile_completion"))
        pair = compare.linked(rows,ref)
        self.assertEqual((pair["n"],pair["metrics"]["Micro"]["denominator"]),(300,953))
        self.assertEqual(pair["metrics"]["Macro"]["des2gen"],190)
        del ref["explicit-single-000"]
        with self.assertRaises(ValueError):
            compare.linked(rows,ref)
