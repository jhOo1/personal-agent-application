from pathlib import Path
import sys
import unittest
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"src"))
from qamc import draft_link as dl
from qamc import draft_bundle as fmt
import draft_link_results as audit


class DraftLink(unittest.TestCase):
    def setUp(self):
        self.view = dict(assignment=dict(query="Plan my party"),decisions=[
            dict(index=0,kind="personal",anchor="my party",evidence=[])])
        self.records = [dict(memory_id=k,text=t) for k,t in [
            ("B","My favorite version is the live recording."),
            ("C","I enjoy walks."),("A","Use the favorite version at the party.")]]
        self.draft = "Use a studio recording."
        self.links = [["studio recording","identify",["A","B"]]]
        self.data = dl.inquiry(self.view,self.records,self.draft)[1]

    def test_identical_sources(self):
        a,b = [dl.project(self.view,self.records,self.draft,self.links,arm)[1]
               for arm in ("flat","linked")]
        self.assertEqual(b.pop("links")[0]["sources"],["A","B"])
        self.assertEqual(a,b)
        self.assertEqual(list(a["records"]),["B","A"])
        self.assertNotIn("walks",json.dumps(a))

    def test_cannot_invent_record_operation_or_draft(self):
        for correction in (["studio","identify",["D"]],["studio","say",["A"]],
                           ["live","combine",["B"]],["studio","identify",["A","A"]],
                           ["studio","identify",[]]):
            with self.assertRaises(ValueError):
                dl.parse(self.data,json.dumps([correction]))
        with self.assertRaises(ValueError):
            dl.project(self.view,self.records[1:],self.draft,self.links,"linked")

    def test_no_change(self):
        self.assertIsNone(dl.project(self.view,self.records,self.draft,[],"flat"))
        self.assertIsNone(dl.project(self.view,self.records,self.draft,None,"linked"))

    def test_single_or_sequence(self):
        first = json.dumps(self.links[0])
        second = json.dumps(["Use a","complete",["A"]])
        self.assertEqual(fmt.parse(self.data,first),self.links)
        for sep in ("\n",", ",",\n"):
            self.assertEqual(len(fmt.parse(self.data,first+sep+second)),2)
        for tail in (" Broken",",","[]","\n[4]"):
            with self.assertRaises(ValueError):
                fmt.parse(self.data,first+tail)

    def test_span_is_never_guessed(self):
        wrong = ["live recording","complete",["B"]]
        self.assertEqual(fmt.parse(self.data,json.dumps([wrong]+self.links)),self.links)
        with self.assertRaises(ValueError):
            fmt.parse(self.data,json.dumps([wrong]))

    def test_no_change_no_regrade(self):
        row = dict(valid=True,operations=[],new=0,selected=0,closed=False,
                   same={"flat":True,"linked":True},scores=dict.fromkeys(audit.ARMS,2))
        self.assertEqual(audit.validate(row,audit.TRACKS[2]),"idle")
        row["scores"]["linked"] = 3
        with self.assertRaises(ValueError):
            audit.validate(row,audit.TRACKS[2])

    def test_scope(self):
        self.assertFalse(dl.eligible(self.view,self.records,[]))
        links = [dict(id=k,d=0,kind="situation") for k in ("A","B")]
        self.assertTrue(dl.eligible(self.view,self.records,links))
        self.view["decisions"][0]["kind"]="independent"
        self.assertFalse(dl.eligible(self.view,self.records,links))
        with self.assertRaises(ValueError):
            dl.inquiry(self.view,self.records,self.draft)


if __name__ == "__main__":
    unittest.main()
