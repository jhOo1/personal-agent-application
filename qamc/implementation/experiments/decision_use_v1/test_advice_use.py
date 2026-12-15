"""Checks on the boundary between the reader and the answer evaluation."""
from itertools import permutations
import unittest

import advice_use_results as use


class AdviceUseTest(unittest.TestCase):
    def test_grounded_read_is_not_a_vote_change(self):
        policy = use.extra.policy
        for perm in permutations("ABC"):
            order = "".join(perm)
            self.assertEqual(policy.should_read("NATIVE_EMPTY", order, 1), order == "BCA")
            self.assertFalse(policy.should_read("NATIVE_OPEN", order, 1))
            self.assertFalse(policy.should_read("NATIVE_EMPTY", order, 2))
        self.assertIsNone(policy.replacement("NATIVE_EMPTY","BCA",[dict(memory_id="M0", text="quiet")],
                                             lambda: {"decisions":[]}))
        self.assertFalse(policy.should_read("NATIVE_EMPTY", None, 1))

    def test_missing_votes_and_shared_first_choice(self):
        out = use.first_choice(dict(x=None, y="BCA", z="BAC"),
                               dict(x="ignore", y="dominate", z="support"))
        self.assertEqual((out["available"],out["missing"],out["top_correct"]), (2,1,1))
        self.assertEqual(out["truth_by_top"]["dominate"], {"support":1})

    def test_profiles_are_grouped_by_question(self):
        def case(q, order, x, y):
            return dict(question=q, action="NATIVE_EMPTY", order=order,
                        scores=dict(v41=dict(Macro=x),first=dict(Macro=y)))
        rows = [case(0,"BCA",0,1)]*3+[case(0,"BAC",0,0),case(1,"BCA",1,1),
                                     case(1,"BAC",0,1),case(2,"BCA",0,1)]
        out = use.question_contrast(rows)
        self.assertEqual(out["questions"], 2)
        self.assertEqual(out["order"]["BCA"]["n"], 4)
        self.assertEqual(out["question_weighted_gap_pp"], 0.0)

    def test_logged_answer_pairs(self):
        data, _ = use.response_report()
        self.assertEqual(data, use.load("advice_use")["response"])
        locked = use.load("within_question")["read"]
        self.assertEqual(data["within_question"]["questions"],locked["mixed"])
        for order, row in data["within_question"]["order"].items():
            for field in ("n","gains","losses"):
                self.assertEqual(row[field],locked["within"][order][field])
        self.assertEqual(data["deployed"]["BCA"]["after"]-data["deployed"]["BCA"]["before"],22)


if __name__ == "__main__":
    unittest.main()
