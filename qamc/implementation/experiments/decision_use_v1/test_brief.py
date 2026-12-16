"""Small constructed checks on the paired endpoint, planning and source separation."""
import json
from pathlib import Path
import sys
import unittest

import brief_resume
import brief_run
from brief_run import rule
sys.path.insert(0,str(Path(__file__).parent/"study"))
import replay_briefs as score


class TestBrief(unittest.TestCase):
    def test_plan(self):
        plans = dict(floor=[dict(kind="voice")],memo=[dict(kind="independent")])
        auth = rule.authorize(plans)
        self.assertEqual(auth["local"],dict(floor=True,memo=False))
        self.assertEqual(auth["whole"],auth["direct"])
        self.assertFalse(any(auth["withhold"].values()))
        scene = brief_run.prepare(None)["00"]
        for part in rule.PARTS:
            left, right = [rule.edit(scene,part,s,False) for s in rule.SLOTS]
            self.assertEqual(left,right)
            self.assertNotIn(scene["left"],json.dumps(left,ensure_ascii=False))
            self.assertEqual(rule.edit(scene,part,"left",True),dict(left,background=[scene["left"]]))

    def test_pair(self):
        pair = {}
        for s in rule.SLOTS:
            pair["floor",s] = {"shown":[s,1],"hidden":["none",0]}
            pair["memo",s] = {"shown":[s,1],"hidden":["left",1]}
        full = score.metric(pair,{"floor":True,"memo":True})
        simple = score.metric(pair,{"floor":True,"memo":False})
        self.assertEqual(full["adequate"],1)
        self.assertEqual(full["joint"],0)
        self.assertEqual(simple["joint"],1)
        self.assertEqual(simple["following"],0)
        self.assertEqual(full["following"],2)
        pair["memo","left"]["hidden"][1] = 0
        self.assertEqual(score.metric(pair,{"floor":True,"memo":False})["joint"],0)
        self.assertEqual(score.sign(6,0),0.03125)
        self.assertEqual(score.sign(1,1),1.0)

    def test_punctuation(self):
        raw = json.dumps([dict(kind="independent",anchor="a poet's background")])
        task = dict(query="How does a poet’s background matter?")
        plan = brief_resume.restore(task,raw)
        self.assertEqual(plan[0]["anchor"],"a poet’s background")
        for invalid in ("poet’s background","a poet’s background a poet’s background"):
            with self.assertRaises((ValueError,AssertionError)):
                brief_resume.restore(dict(query=invalid),raw)

    def test_blind_scoring_schema(self):
        valid = [dict(side="P",quality=1),dict(side="X",quality=0)]
        self.assertEqual(brief_run.grade_parse(json.dumps(valid)),valid)
        for invalid in (valid[:1],valid+[valid[0]],[dict(side="A",quality=0)]*2):
            with self.assertRaises(ValueError):
                brief_run.grade_parse(json.dumps(invalid))


if __name__=="__main__":
    unittest.main()
