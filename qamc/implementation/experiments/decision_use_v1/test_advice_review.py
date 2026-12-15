import copy
import unittest

import advice_review_results as review


class ReviewTest(unittest.TestCase):
    def test_check_outcomes(self):
        rows = review.load("advice_review")
        grades = review.load("advice_review_grading")
        self.assertEqual(review.summarize(rows,grades),review.load("advice_review_stats"))

    def test_same_text_same_score(self):
        score = dict.fromkeys(review.aux.FIELDS,0)
        groups = dict.fromkeys(review.ARMS,0)
        scores = {k:copy.deepcopy(score) for k in groups}
        review.verify(scores,groups)
        scores["optional"].update(Macro=1,Micro=1)
        with self.assertRaises(ValueError):
            review.verify(scores,groups)

    def test_nontriggering_responses_are_retained(self):
        rows = review.load("advice_review")
        grades = review.load("advice_review_grading")
        rec = next(x for x in rows["rows"].values() if x["decision"]=="keep")
        rec["changed"]=True
        with self.assertRaises(ValueError):
            review.summarize(rows,grades)


if __name__=="__main__":
    unittest.main()
