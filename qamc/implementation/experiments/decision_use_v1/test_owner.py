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
        self.assertEqual(owner_results.selected(mask,"owned_specific"),"repeat")
        self.assertEqual(owner_results.selected(mask,"owned_generic"),"generic")
        self.assertEqual(owner_results.selected(mask,"specific"),"specific")

    def test_positive_overlap_separate_from_inaction(self):
        keys = set("abcd")
        row = dict(questions=1,added=dict(specific=1))
        first = {k:row for k in keys}
        data = dict(rows=first,old={k:dict(specific=k in "ab",generic=False) for k in keys},
                    fresh={k:dict(specific=k in "bc",generic=False) for k in keys})
        stats = owner_results.stability(first,data,keys)
        self.assertEqual(stats["owned_specific"],dict(first=2,fresh=2,both=1,either=3,neither=1))


if __name__ == "__main__":
    unittest.main()
