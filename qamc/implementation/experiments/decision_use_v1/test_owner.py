from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import decision_owner as ownership
import owner_results


class Ownership(unittest.TestCase):
    def setUp(self):
        self.view = dict(assignment=dict(query="My partner and I are considering our trip to the armory"),
                         decisions=[dict(index=i,kind=kind,anchor=anchor) for i,(kind,anchor)
                                    in enumerate([("personal","My partner"), ("personal","our trip"),
                                                  ("independent","our trip"),("personal","the armory"),
                                                  ("personal","my birthday")])])

    def test_owner_in_public_decision(self):
        self.assertEqual(ownership.candidates(self.view), {0,1})
        self.assertFalse(ownership.allowed(self.view,{}))
        both = dict(a=(0,"preference"),b=(1,"situation"))
        self.assertTrue(ownership.allowed(self.view,both))
        self.assertFalse(ownership.allowed(self.view,dict(**both,c=(2,"situation"))))

    def test_writer_choice_ignores_score(self):
        mask = dict(specific=False,generic=True)
        for score in (1,2,3):
            row = dict(scores={"repeat":score})
            self.assertEqual(owner_results.selected(row,mask,"owned_specific"),"repeat")
            self.assertEqual(owner_results.selected(row,mask,"owned_generic"),"generic")
            self.assertEqual(owner_results.selected(row,mask,"specific"),"specific")


if __name__ == "__main__":
    unittest.main()
