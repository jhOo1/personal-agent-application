import unittest
import json

import need_gate as g
import need_priority as p


class NeedTests(unittest.TestCase):
    def test_provenance(self):
        x=g.payload({"query":"menu","role":"hidden"},[{"text":"quick meal","intent":"private"}],"make broth")
        self.assertEqual(set(x),{"request","record","draft"})
        proof=dict(source="quick",passage="broth",decision="change time",need=2)
        self.assertEqual(g.parse(json.dumps(proof),x),2)
        for k,v in [("source","wrong"),("passage","new"),("decision"," "),("need",True),("need",0)]:
            with self.assertRaises(ValueError):
                g.parse(json.dumps({**proof,k:v}),x)

    def test_matrix(self):
        self.assertEqual([g.act("BAC",n) for n in [None,0,1,2]],[False,False,False,True])
        self.assertEqual([g.act("BCA",n) for n in [None,0,1,2]],[False,False,True,True])
        for order in ("CBA","ABC",None):
            with self.assertRaises(ValueError):
                g.act(order,1)

    def setUp(self):
        self.items=[p.Review("a","BCA",1,True),p.Review("b","BCA",2,False),
                    p.Review("c","BAC",2,True),p.Review("d","BCA",1,False),
                    p.Review("e","BCA",0,False)]

    def test_both_signals_change_the_decision(self):
        self.assertEqual(p.allocate(self.items,1),{"b":1})
        self.assertEqual(set(p.allocate(self.items,100)),set("abd"))
        self.assertEqual(p.allocate(self.items,1,"linked"),{"a":1})
        self.assertEqual(p.allocate(self.items,1,"need",expectation=True),dict(b=0.5,c=0.5))
        self.assertEqual(p.allocate(self.items,2,expectation=True),dict(a=0.5,b=1,d=0.5))
        self.assertEqual(p.allocate(self.items,2),p.allocate(reversed(self.items),2))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            p.allocate(self.items*2,3)
        with self.assertRaises(ValueError):
            p.allocate(self.items,-1)
        with self.assertRaises(ValueError):
            p.Review("a","BAC",4,False)

    def test_missing_assessment(self):
        missing=p.Review("x","BCA",None,False)
        self.assertFalse(p.priority(missing))
        self.assertTrue(p.priority(missing,"rank"))
        self.assertFalse(p.allocate([missing],2))

if __name__=="__main__":
    unittest.main()
