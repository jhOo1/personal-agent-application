"""Tests for a joint decision whose two components have different dependencies."""
import copy
from fractions import Fraction
import itertools
import unittest

import split_design as design
import split_results as stats
import split_patterns as patterns


def mock_data():
    rows = {}
    for label, (k,info) in stats.reference(design.scenes()).items():
        rows[label]=dict(key=k, steps={a:1 for a in stats.METHODS},
            events={a:stats.sha(a) for a in stats.METHODS},
            hashes={a:stats.sha(info["target"]) for a in stats.ARMS},
            guesses={a:dict(info["target"]) for a in stats.ARMS},
            info=dict(review="keep",edit=False,invalid=False))
    return dict(version=stats.LOCK,roster=stats.DIGEST,rows=rows)


class Split(unittest.TestCase):
    def test_observed_conflicts(self):
        report = patterns.verify()
        conflicts = report["group"]["conflict"]
        self.assertEqual([conflicts[k+"_same"] for k in ("v41", "candidate", "direct")],
                         [14, 2, 0])
        self.assertEqual([conflicts[k+"_solo_pick"] for k in ("v41", "candidate", "direct")],
                         [13, 16, 16])

    def test_trace_requires_every_input(self):
        data = mock_data()
        trace = dict(roster=stats.DIGEST, by_input={})
        with self.assertRaisesRegex(ValueError, "Trace does not cover"):
            patterns.describe(data, trace)

    def test_constructor(self):
        seen=set()
        for i,s in enumerate(design.scenes()):
            q,h,r = design.example(s,i,0)
            u,j,v = design.example(s,i,1)
            self.assertEqual(q,u)
            self.assertEqual(r["target"]["report"],v["target"]["report"])
            self.assertNotEqual(r["target"]["pick"],v["target"]["pick"])
            self.assertEqual(sum(x!=y for x,y in zip(h,j)),1)
            self.assertTrue(all(design.CUE in x[i%2]["text"] for x in (h,j)))
            for form in design.RESPONSES:
                a,b,g = design.example(s,i,0,form)
                self.assertEqual(b,h)
                self.assertEqual(g["target"],{form:r["target"][form]})
                self.assertIn(design.ASK[form],q["query"])
                self.assertIn(design.ASK[form],a["query"])
            kind,t,flip,order = design.layout(i)
            a,b=t
            rates = set()
            for x,y in itertools.product(range(a[2]+1),range(b[2]+1)):
                gap = Fraction(a[1]+x,a[0])-Fraction(b[1]+y,b[0])
                rates.add("A" if gap>0 else "B" if gap<0 else "TIE")
            self.assertEqual(r["target"]["report"],next(iter(rates)) if len(rates)==1 else "UNKNOWN")
            seen.add((kind,a[0]>b[0],flip,order))
        self.assertEqual(len(seen),32)

    def test_decoder(self):
        fields=design.RESPONSES
        self.assertEqual(design.decode(" **REPORT**: tie | Pick=<A>\nRationale",fields),
                         {"report":"TIE","pick":"A"})
        self.assertEqual(design.decode("REPORT=UNKNOWN.",("report",)),{"report":"UNKNOWN"})
        for x in ["", "A B", "PICK=A", "PICK=C REPORT=A", "PICK=AA REPORT=B",
                  "PICK=TIE REPORT=A", "PICK=A, PICK=B", "PICK=A REPORT=A or B",
                  "PICK=A REPORT=A REPORT=A", "Answer\nPICK=A REPORT=B"]:
            self.assertEqual(design.decode(x,fields),{})

    def test_complete_case(self):
        data=mock_data()
        result=stats.report(data,100)
        self.assertFalse(result["clears"])
        for item in result["summary"].values():
            for value in item.values():
                self.assertEqual((value["pick"],value["report"],value["both"],value["topics"]),
                                 (64,64,64,32))
                self.assertEqual((value["conflict_correct"],value["aligned_correct"]),(16,16))

    def test_constant_wrong_reports_and_abstentions(self):
        data=mock_data()
        for label,row in data["rows"].items():
            if not label.endswith("joint"):
                continue
            guess=row["guesses"]["direct"]
            guess["report"]="B" if guess["report"]=="A" else "A"
            row["hashes"]["direct"]=stats.sha(guess)
            row["guesses"]["v41"]={}
            row["hashes"]["v41"]=stats.sha("")
        result=stats.report(data,100)
        self.assertTrue(result["clears"])
        bad=result["summary"]["joint"]["direct"]
        self.assertEqual(bad["report_invariant"],32)
        self.assertEqual(bad["wrong_invariant"],32)
        self.assertEqual(bad["report_pair"],0)
        self.assertEqual(bad["topics"],0)
        self.assertEqual(result["summary"]["joint"]["v41"]["report_invariant"],0)
        self.assertEqual(result["summary"]["joint"]["v41"]["parse_fail"],64)

    def test_trace_tamper(self):
        base=mock_data()
        for what in ["lost","version","identical","edit","key"]:
            data=copy.deepcopy(base)
            k=next(iter(data["rows"]))
            row=data["rows"][k]
            if what=="lost":
                del data["rows"][k]
            if what=="version":
                data["version"]="bad"
            if what=="identical":
                row["guesses"]["candidate"]={}
            if what=="edit":
                row["hashes"]["candidate"]=stats.sha("changed")
            if what=="key":
                row["key"]="different"
            with self.assertRaises(ValueError):
                stats.validate(data)

    def test_inference(self):
        self.assertEqual(stats.holm(dict(x=.01,y=.019)),dict(x=.02,y=.02))
        self.assertEqual(stats.sign(0,0),1)
        self.assertEqual(stats.sign(0,6),.03125)
        self.assertEqual(stats.sign(3,3),1)
        self.assertEqual(stats.contrast([0]*32,[1]*32,200)["ci"],[100,100])


if __name__=="__main__":
    unittest.main()
