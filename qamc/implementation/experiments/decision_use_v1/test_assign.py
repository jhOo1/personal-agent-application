"""Stress the public readout using unchanged, out-of-range and crafted sibling cases."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import assign_results as compare
from assign_screen import criteria


def fixture():
    original=compare.prior()[2]
    _,values,_ = compare.rp.recover()
    rows = {}
    for k,r in compare.screen().items():
        if k.startswith("rp_"):
            score = values[k[3:]]["candidate"]
        else:
            i,j = map(int,k.split("-"))
            score = original[i][j]
        rows[k] = dict(scores=dict.fromkeys(compare.ARMS,score),same=True,
                       **{f:r[f] for f in ("links","extra_characters","flags")})
    return dict(version=compare.LOCK,rows=rows)


class AssignmentGrading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zero = fixture()

    def test_identity(self):
        r = compare.report(self.zero,intervals=False)
        self.assertEqual(r["same_text"],239)
        self.assertEqual(r["advice"]["counts"]["archive"],r["advice"]["counts"]["linked"])
        self.assertEqual(r["persistence"]["counts"]["archive"],r["persistence"]["counts"]["flat"])
        self.assertEqual(r["persistence"]["interaction"],{})

    def test_coverage(self):
        x=deepcopy(self.zero)
        x["rows"].popitem()
        with self.assertRaises(ValueError):
            compare.report(x,False)

    def test_inconsistent_shared_grade(self):
        x=deepcopy(self.zero)
        k=next(iter(x["rows"]))
        x["rows"][k]["scores"]["flat"]=None
        with self.assertRaises(ValueError):
            compare.report(x,False)

    def test_one_bu_score(self):
        x=deepcopy(self.zero)
        k=next(k for k in x["rows"] if not k.startswith("rp_") and int(k[:3])>=400)
        x["rows"][k].update(same=False,scores=dict(flat=2,linked=3))
        result=compare.report(x,False)["persistence"]["changes"]["linked"]
        self.assertEqual(result["mean"],0.3333)
        self.assertEqual(result["gained"],[int(k[:3])])
        x["rows"][k]["scores"]["linked"]=4
        with self.assertRaises(ValueError):
            compare.report(x,False)

    def test_sibling_interaction(self):
        x=deepcopy(self.zero)
        slots=compare.switching(compare.screen())
        overlap=({k[:3] for k in slots["cross"] if not k.startswith("rp_")} &
                 {k[:3] for k in slots["other"] if not k.startswith("rp_")})
        self.assertEqual(len(overlap),3)
        for prefix in overlap:
            for k in x["rows"]:
                if k.startswith(prefix+"-"):
                    x["rows"][k].update(same=False,scores=dict(flat=3,linked=1))
        d=compare.report(x,False)["persistence"]
        self.assertTrue(d["interaction"])
        self.assertEqual(set(d["interaction"].values()),{1})
        self.assertEqual(d["changes"]["cross"]["gained"],[])
        self.assertEqual(d["changes"]["other"]["gained"],[])

    def test_swap_excludes_complete_source_grid(self):
        packet = dict(decisions=[{},{}],quotes=[dict(source=k,kind="constraint") for k in ("x","y")],
                      uses=["require","require"],links=[(0,0,0),(1,1,1)])
        self.assertTrue(criteria(packet)["same_use_swap"])
        packet["links"] += [(1,0,0),(0,1,1)]
        self.assertFalse(criteria(packet)["same_use_swap"])

    def test_single_link_can_have_more_than_one_target(self):
        packet = dict(decisions=[{},{}],quotes=[{"source":"x"}],uses=["require"],links=[(0,0,0)])
        self.assertFalse(criteria(packet)["singleton"])
        packet["decisions"].pop()
        self.assertTrue(criteria(packet)["singleton"])


if __name__=="__main__":
    unittest.main()
