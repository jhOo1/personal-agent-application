from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import common_choice as rule


class SharedChoice(unittest.TestCase):
    def setUp(self):
        self.who = "my roommate"
        self.rows = [dict(memory_id=k,text=t) for k,t in (
            ("X","I prefer blue"),("Y","I like a blue border"),("Z","I cannot tolerate scents"))]
        self.v = dict(assignment=dict(query="Choose for me and my roommate"),decisions=[
            dict(kind="choice",index=0,anchor="Choose",evidence=[
                dict(source=r["memory_id"],evidence=r["text"],kind="preference",use="rank")
                for r in self.rows[:2]])])

    def apply(self,role,arm,who=None):
        return rule.project(self.v,self.rows,self.who if who is None else who,
                            role,{"Z":self.rows[2]["text"]},arm)

    def test_without_evidence_of_consent(self):
        self.assertTrue(rule.eligible(self.v))
        self.assertFalse(self.apply("unilateral","withdraw")["decisions"][0]["evidence"])
        out = self.apply("unilateral","veto")
        self.assertFalse(out["decisions"][0]["evidence"])
        self.assertEqual(out["decisions"][1]["evidence"][0]["source"],"Z")
        self.assertEqual(out["decisions"][1]["evidence"][0]["kind"],"constraint")
        self.assertEqual(len(self.v["decisions"]),1)

    def test_unchanged(self):
        for arm in ("repeat","withdraw","veto"):
            self.assertIs(self.apply("covered",arm),self.v)
            self.assertIs(self.apply("unilateral",arm,""),self.v)
        self.v["decisions"][0]["evidence"][1]["source"]="X"
        self.assertFalse(rule.eligible(self.v))

    def test_no_unbound_source(self):
        with self.assertRaises(ValueError):
            self.apply("unilateral","veto","stranger")
        data = rule.inquiry(self.v["assignment"],self.rows,self.who)[1]
        self.assertEqual(rule.parse(data,'["unilateral",[["Z","cannot tolerate scents"]]]')[0],
                         "unilateral")
        for raw in ('["unilateral",[["Z","no sunlight"]]]','["unilateral",[["Q","no"]]]',
                    '["maybe",[]]'):
            with self.assertRaises(ValueError):
                rule.parse(data,raw)


if __name__ == "__main__":
    unittest.main()
