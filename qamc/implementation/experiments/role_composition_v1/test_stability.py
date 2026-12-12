"""Small exact controls for the policy envelope and missing-value endpoints."""
from itertools import product
from math import comb
from unittest import TestCase
from stability import F, pair, point


def row(n,x,y):
    return dict(positions=n, scores={"x":dict(Micro=x),"y":dict(Micro=y)})


class EnvelopeTest(TestCase):
    def test_published_means_do_not_identify_two_checks(self):
        rows=[row(1,0,0),row(4,1,2),row(4,3,2)]
        bounds,depth=pair(rows,"x","y")
        self.assertEqual(point(bounds["one"][0]),0)
        self.assertEqual(point(bounds["all"][0]),0)
        self.assertEqual(depth[4][0][1]/2,F(1,12))

    def test_all_policies_and_completions(self):
        rows=[row(1,1,0),row(2,0,1),row(3,None,2),row(3,1,2),row(4,3,None)]
        bounds,_=pair(rows,"x","y")
        for p in (F(0),F(1,3),F(1,2),F(1)):
            vals=[]
            for a,b,c,x,y in product(range(1,3),range(1,4),range(1,5),range(4),range(5)):
                d=(F(-comb(1,a),comb(2,a))
                   +F(comb(x,b)+comb(1,b)-2*comb(2,b),comb(3,b))
                   +F(comb(3,c)-comb(y,c),comb(4,c)))
                vals.append(1-p+p*d/4)
            self.assertEqual([point(v,p) for v in bounds['free']],[min(vals),max(vals)])

    def test_invalid_is_not_unknown(self):
        r=row(2,None,2)
        r['status']={'x':'INVALID_FULL_RANK','y':'GRADED'}
        bounds,_=pair([row(1,1,1),r],"x","y")
        self.assertEqual([point(v) for v in bounds["free"]],[F(-1,2)]*2)
