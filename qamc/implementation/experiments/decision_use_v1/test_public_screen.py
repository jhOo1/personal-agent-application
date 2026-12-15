import unittest
from collections import Counter
import public_screen_results as study
from public_screen import blocks, select, parse, QUOTAS


class PublicScreenTest(unittest.TestCase):
    def test_priorities(self):
        for raw, expected in ((" 0",0), ("4\n",4), ("5",None), ("4.0",None),
                              ("0 or 2",None), (None,None)):
            self.assertEqual(parse(raw),expected)

    def test_shortlist_preserves_sibling_counts(self):
        keys = study.load("independent")["rows"].keys() - study.load("bound_check")["rows"].keys()
        groups = blocks(keys)
        scores = {k:0 for k in groups}
        shortlist = select(keys,scores)
        self.assertEqual(Counter(map(len,blocks(shortlist).values())), QUOTAS)
        self.assertEqual(len(shortlist),283)
        self.assertEqual(shortlist,select(sorted(keys, reverse=True),scores))
        highest = (keys - shortlist).pop().split("-")[0]
        scores[highest] = 4
        self.assertTrue(set(groups[highest]) <= select(keys,scores))
        scores[highest] = True
        with self.assertRaises(ValueError):
            select(keys,scores)

    def test_full_replay(self):
        data = study.load("public_screen")
        result = study.report(data, False)
        self.assertEqual(result["private"]["passes"],[200,186,98])
        prior = study.load("review_budget")["rows"]
        match = next(r for k,r in data["rows"].items() if k in prior)
        match["score"] = 1 + match["score"] % 5
        with self.assertRaises(ValueError):
            study.report(data, False)

    def test_changed_decisions(self):
        diff = study.disagreement()
        self.assertEqual([i["task"] for i in diff["decisions"]],[306,324,394])
        self.assertEqual(diff["approvals"],102)
        self.assertEqual([diff["totals"][k]["passes"][1] for k in
                          ("shared","private","public","union")], [186,186,187,187])
