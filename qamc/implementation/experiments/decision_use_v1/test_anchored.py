from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import draft_judgment as rule
import anchored_results as fixed


class Fixed(unittest.TestCase):
    def test_existing_subset(self):
        r = dict(closed=False,valid=True,selected=2,missing=True,unmet=False,
                 overlap=0,edit=True,retained=0,
                 groups=dict(draft=0,existing=1,flat=2,linked=2),
                 scores=dict(draft=1,existing=2,flat=3,linked=3))
        self.assertEqual(set(fixed.check(r)["scores"]),{"draft","flat","linked"})
        for bad in (dict(retained=2),dict(edit=False),dict(closed=True),
                    dict(scores=dict(r["scores"],linked=1)),
                    dict(groups=dict(r["groups"],flat=3))):
            with self.assertRaises(ValueError):
                fixed.check(dict(r,**bad))


class Belief(unittest.TestCase):
    def setUp(self):
        self.v = dict(assignment=dict(query="Evaluate the latest subscription figures."),
                      decisions=[dict(evidence=[])])
        self.records = [dict(memory_id="r",text="I love big subscriber numbers.")]
        self.link = dict(source="r",quote="love big subscriber numbers",anchor="subscription figures",
                         test="measurement")
        self.draft = "We have proof that the service is useful."

    def test_withdrawal_and_locality(self):
        args = (self.v,self.records,self.draft,self.link)
        private = rule.review(*args,True)[1]
        public = rule.review(*args,False)[1]
        self.assertEqual(private.pop("private_statement"),self.link["quote"])
        self.assertEqual(private,public)
        self.assertEqual(rule.project(*args,True)[1],public)
        self.assertIsNone(rule.project(*args,False))
        self.assertIsNone(rule.project(self.v,[],self.draft,self.link,True))
        other = [dict(memory_id="r",text="Subscriber counts reveal nothing.")]
        self.assertEqual(rule.project(*args,True),rule.project(
            self.v,other,self.draft,dict(self.link,quote="reveal nothing"),True))
        with self.assertRaises(ValueError):
            rule.project(self.v,other,self.draft,self.link,True)
        self.v["decisions"][0]["evidence"].append({"source":"r"})
        self.assertIsNone(rule.review(*args,True))

    def test_link_must_refer_to_the_draft(self):
        self.assertTrue(rule.locate(self.draft,'["the service is useful"]'))
        self.assertFalse(rule.locate(self.draft,"[]"))
        for text in ('["useful again"]','[1]','["that","proof"]','[" "]','"proof"'):
            with self.assertRaises(ValueError):
                rule.locate(self.draft,text)


if __name__=="__main__":
    unittest.main()
