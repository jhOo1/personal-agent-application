"""Test the short pilot on in-memory fixtures, with no real annotation files."""
from collections import Counter
from unittest import TestCase
import pilot_blind_letters as pilot


def fixture():
    return {f"{a}{s}{i}":dict(key=f"{s}{i}-"+a,qwen=int(i%2==0),ds=int((i+s)%2==0),
                             applies=[True]*5)
            for a,s,n in [("q",1,96),("q",0,89),("d",1,70),("d",0,77)]
            for i in range(n)}


class PilotTests(TestCase):
    def test_stratification(self):
        key=fixture()
        w=pilot.sample(key)
        self.assertEqual(Counter(k[:2] for k in w),{"q0":12,"q1":12,"d0":12,"d1":12})
        self.assertAlmostEqual(sum(w.values()),780)
        for a in "qd":
            self.assertAlmostEqual(sum(v for k,v in w.items() if k.startswith(a)),390)
        self.assertEqual(pilot.sample(dict(reversed(list(key.items())))),w)
        self.assertNotEqual(pilot.order("A",w),pilot.order("B",w))

    def test_requires_complete_ballots(self):
        key=fixture()
        w=pilot.sample(key)
        def form(reviewer):
            return dict(name="qamc-human-pilot-"+reviewer,
                        votes={k:dict(labels=["5" if key[k]["qwen"] else "3"]+["Follows"]*5)
                               for k in w})
        a,b=form("A"),form("B")
        out=pilot.summarize(key,a,b)
        self.assertEqual(out["on_disagreements"]["A"]["matches_qwen"],24)
        self.assertEqual(out["weighted_agreement"]["A-B"]["agreement"],1)
        self.assertAlmostEqual(out["weighted_agreement"]["B-ds"]["agreement"],614/780,places=5)
        b["votes"][next(iter(w))]["labels"][0]=""
        partial=pilot.summarize(key,a,b)
        self.assertEqual(partial["completed"],{"A":48,"B":47})
        self.assertNotIn("weighted_agreement",partial)
        with self.assertRaises(ValueError):
            pilot.summarize(key,a,a)
