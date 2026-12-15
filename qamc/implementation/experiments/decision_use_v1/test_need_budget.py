"""No external calls. Use --check as a separate exhaustive ledger check."""
import json
import unittest
from fractions import Fraction
from random import Random

import need_budget as a
from need_priority import allocate


def score(n,judge=1.5):
    return {k:(n if k in ("Micro","Macro") else judge) for k in a.FIELDS}


def case(i,group,order,grade,linked,net):
    base=score(int(net<0))
    after=score(int(net>0))
    return dict(key=str(i),group=group,order=order,grade=grade,linked=linked,n=1,
                base=base,rescue=after,existing=after if linked else base,optional=after)


class TestNeedBudget(unittest.TestCase):
    def setUp(self):
        self.rows=[case(1,0,"BCA",2,False,1),case(2,0,"BCA",1,True,0),
                   case(3,1,"BCA",0,True,-1),case(4,2,"BAC",2,True,1),
                   dict(key="5",group=3,order=None,grade=None,n=3),
                   dict(key="6",group=3,order="BAC",grade=0,n=1)]

    def test_no_imputation_and_no_second_order_override(self):
        t=a.report(self.rows,draws=0)
        self.assertEqual((t["groups"],t["n"],t["positions"],t["k"]),(4,6,8,2))
        self.assertEqual(t["full"]["binary"]["writes"],2)
        self.assertEqual(t["full"]["binary"]["delta"]["Macro"],1)
        self.assertEqual(t["full"]["free"]["delta"]["Macro"],2)
        gap=t["contrasts"]["binary_vs_original"]
        self.assertEqual((gap["gain"],gap["loss"]),(2,0))
        self.assertEqual(gap["difference"]["Micro"],25)
        self.assertAlmostEqual(gap["difference"]["Macro"],100/3,places=4)
        self.assertEqual(t["curve"]["3"]["joint"]["writes"],2)
        self.assertEqual(t["curve"]["3"]["rank"]["writes"],3)
        self.assertEqual(t["matched"]["rescue"]["binary"]["joint_l1"],0)
        self.assertEqual(t["by_need"]["BCA_2"]["fallback"]["wins"],1)

    def test_exact_tie_and_capacity(self):
        rows=self.rows+[case(7,2,"BCA",1,False,-1)]
        self.assertEqual(a.policy(rows,"joint",2)["delta"]["Macro"],.5)
        self.assertAlmostEqual(a.policy(rows,"binary",2)["joint_l1"],2/3,places=5)
        self.assertEqual(a.policy(rows,"joint",0)["writes"],0)
        self.assertEqual(a.policy(rows,"joint",10)["writes"],3)
        self.assertEqual(a.policy(rows,"binary",3),a.policy(rows,"joint",3))

    def test_dynamic_cap_with_repeated_groups(self):
        rng=Random(a.SEED)
        gaps={m:[] for m in a.RULES[:-1]}
        for _ in range(100):
            # Resample question IDs, retaining all profiles and giving copies different keys.
            rows=[dict(x,key=f"{i}-{x['key']}") for i,g in enumerate(rng.choices(range(4),k=4))
                  for x in self.rows if x["group"]==g]
            k=a.quota(rows)
            gain={}
            for mode in a.RULES:
                weights=allocate([a.item(r) for r in rows if r["order"]],k,mode,expectation=True)
                gain[mode]=sum((weights[r["key"]]*a.gain(r) for r in rows if r["key"] in weights),Fraction())
            for mode in gaps:
                gaps[mode].append(float(100*(gain["joint"]-gain[mode])/len(rows)))
        self.assertEqual(a.resample(self.rows,100),{m:a.quantiles(v) for m,v in gaps.items()})

    def test_finite_severity_binary_correctness(self):
        a.validate_single(score(1))
        for x in (-1,6,float("inf"),float("nan"),True):
            with self.assertRaises(ValueError):
                a.validate_single(score(1,x))
        for x in (False,True,1.0,2):
            with self.assertRaises(ValueError):
                a.validate_single(score(x))

    def test_heldout_integrity(self):
        if not (a.HERE/"need_paired.json").is_file():
            self.skipTest("Run after the independent panel is available")
        ledger=json.loads((a.HERE/"need_paired.json").read_bytes())
        self.assertEqual(len(a.heldout(ledger)),361)
        for k in ("inputs","model","version"):
            with self.assertRaises(ValueError):
                a.heldout(dict(ledger,**{k:"changed"}))
        ledger["rows"][0]["group"]=-1
        with self.assertRaises(ValueError):
            a.heldout(ledger)


if __name__=="__main__":
    unittest.main()
