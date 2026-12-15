import unittest
import recipient_choice as rc


class RecipientTest(unittest.TestCase):
    def test_withhold_only_style(self):
        source = dict(assignment="notify", author_style=["short"], draft="secret", score=5)
        cases = dict(rc.inputs(source, dict(incumbent="old",short="proposal")))
        self.assertEqual(len(cases),4)
        for i, (a,b) in enumerate([("old","proposal"),("proposal","old")]):
            task = dict(assignment="notify",A=a,B=b)
            self.assertEqual(cases["task",i],task)
            self.assertEqual(cases["style",i],dict(task,author_style=["short"]))

    def test_strict_read(self):
        for s in ('{"choice":"A","choice":"B"}','["A"]','{"choice":"C"}',
                  '{"choice":"A","extra":1}',"A", '{"choice":null}'):
            with self.assertRaises(ValueError):
                rc.vote(s)
        self.assertEqual(rc.vote('{"choice":"equal"}'),"equal")

    def test_one_veto_in_either_position(self):
        for x in ("A","B","equal","invalid"):
            for y in ("A","B","equal","invalid"):
                can_edit = x in ("B","equal") and y in ("A","equal")
                self.assertEqual(rc.resolve([x,y]),"short" if can_edit else "incumbent")
        for malformed in ([], ["A"], ["bogus","A"]):
            with self.assertRaises(ValueError):
                rc.resolve(malformed)
