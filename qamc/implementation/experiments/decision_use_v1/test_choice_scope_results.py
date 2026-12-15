import unittest
import choice_scope_results as s


class Reassembly(unittest.TestCase):
    def test_control_closes_comparison(self):
        outcome = s.report(s.load("choice_scope"))
        self.assertEqual(outcome,s.load("choice_scope_stats"))
        self.assertFalse(outcome["advance"])
        for a in s.ARMS:
            self.assertEqual(outcome[a]["policy"]["topics"],32)
            self.assertEqual(outcome[a]["policy"]["passes"],[200,186,98])
            self.assertEqual(outcome[a]["history"]["approved"],0)

    def test_unapproved_or_replaced_result(self):
        for problem in ("replaced","extra","relabel","drop"):
            with self.subTest(problem=problem):
                data = s.load("choice_scope")
                item = data["rows"]["12-0-joint"]["conditions"]["whole"]
                if problem=="extra":
                    item["allowed"] = [0,1]
                if problem=="relabel":
                    item["outcome"] = {}
                if problem=="replaced":
                    item["answer"] = "a"*64
                if problem=="drop":
                    data["rows"].pop("092-0")
                with self.assertRaises(ValueError):
                    s.verify(data,s.load("disputed"))
