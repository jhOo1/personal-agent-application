import unittest

from assembly_design import choose, menus, parse
from assembly_results import outcome
import assembly_many
import assembly_many_results


class Discovery(unittest.TestCase):
    def test_shared_pair_credit_is_about_the_new_proposal(self):
        for _, case in assembly_many.menus():
            a, b, c = sorted(set(case["optimal"]))
            row = dict(seed=list(a), profiles=[dict(outputs=dict(public=list(b), compiled=list(opt)))
                                               for opt in case["optimal"]])
            r = assembly_many_results.score(case, row, "compiled")
            self.assertEqual((r["shared_pairs"], r["different_pairs"]), (3, 12))
            self.assertEqual(r["shared_missing_public"], 1)
            self.assertEqual(r["shared_both_added"], 1)
            self.assertEqual(r["shared_one_added"], 0)
            row["profiles"][case["optimal"].index(c)]["outputs"]["compiled"] = None
            r = assembly_many_results.score(case, row, "compiled")
            self.assertEqual(r["shared_both_added"], 0)
            self.assertEqual(r["shared_one_added"], 1)

    def test_catalog_structure(self):
        seen = set()
        for key, case in menus():
            self.assertEqual(len(case["prices"]), 12)
            self.assertEqual(len(set(case["prices"].values())), 12)
            self.assertEqual(case["shared"], case["optimal"][0] == case["optimal"][1])
            self.assertEqual(case["covered"], case["plain"] in case["optimal"])
            seen.add(key)
            for j in range(2):
                self.assertEqual(choose(case, case["prices"].keys(), j), case["optimal"][j])
                self.assertIsNone(choose(case, [None], j))
                self.assertIsNone(parse(case, '["X","Z"]'))
        self.assertEqual(len(seen), 16)

    def test_credit_requires_an_added_candidate(self):
        for _, m in menus():
            seed = list(m["plain"])
            people = [dict(outputs=dict(public=seed, compiled=list(opt))) for opt in m["optimal"]]
            row = dict(seed=seed, profiles=people)
            x = outcome(m, row, "compiled")
            self.assertEqual(x["solved_pair"], 1)
            self.assertEqual(x["new_shared"], int(m["shared"] and not m["covered"]))
            self.assertEqual(x["cross_new_optimal"], 2 * int(m["shared"] and not m["covered"]))
            self.assertEqual(x["new_optimum"], sum(o != m["plain"] for o in m["optimal"]))
            self.assertEqual(outcome(m, row, "public")["new_optimum"], 0)
            for p in people:
                p["outputs"]["compiled"] = list(next(x for x in m["prices"] if x not in m["optimal"]))
            self.assertEqual(outcome(m, row, "compiled")["new_optimum"], 0)

    def test_blocked_bundle_never_selected(self):
        for _, m in menus():
            bad = next((x, y) for x in m["left"] for y in m["right"] if (x,y) not in m["prices"])
            self.assertIsNone(choose(m, [bad], 0))
            self.assertIsNone(choose(m, [bad], 1))
