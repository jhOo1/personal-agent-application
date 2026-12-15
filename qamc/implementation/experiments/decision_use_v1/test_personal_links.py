from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import personal_links as rule


class LinkChecks(unittest.TestCase):
    def setUp(self):
        self.view = dict(assignment=dict(query="Plan our club dinner"),
                         decisions=[dict(index=0, kind="independent", evidence=[]),
                                    dict(index=1, kind="personal",
                                         evidence=[dict(source="p", evidence="the club")])])
        self.records = [dict(memory_id=k, text=t) for k, t in
                        [("p", "the club"), ("q", "A friend needs a step-free entrance"),
                         ("r", "We like folk music")]]
        self.data = rule.inquiry(self.view, self.records, "linked")[1]

    def test_withheld_only(self):
        self.assertEqual(self.data["omitted"], self.records[1:])
        self.assertEqual(self.data, rule.inquiry(self.view, self.records, "direct")[1])
        self.assertTrue(rule.eligible(self.view, self.records, []))
        self.assertFalse(rule.eligible(self.view, self.records[:1], []))
        self.assertIs(rule.project(self.view, self.records, {}), self.view)

    def test_gate(self):
        self.view["decisions"][1]["evidence"] = []
        one = dict(id="q", d=1, kind="situation")
        for two in [one, dict(one, id="r", d=0), dict(one, id="r", kind="view")]:
            self.assertFalse(rule.eligible(self.view, self.records, [one, two]))
        self.assertTrue(rule.eligible(self.view, self.records, [one, dict(one, id="r")]))
        self.view["decisions"][1]["kind"] = "independent"
        self.assertFalse(rule.candidate(self.view, self.records))

    def test_structural_checks(self):
        for bad in ['["q"]', '[["p",1,"situation"]]', '[["x",1,"preference"]]',
                    '[["q",true,"constraint"]]', '[["q",0,"situation"]]',
                    '[["q",1,"view"]]', '[["r",1,"prefer"]]',
                    '[["r",1,"situation"],["r",1,"preference"]]']:
            with self.assertRaises(ValueError):
                rule.parse(self.data, bad)
        with self.assertRaises(ValueError):
            rule.inquiry(self.view, self.records * 2, "linked")
        for bad in [{"q": (0, "constraint")}, {"p": (1, "situation")}, {"q": (1, "view")}]:
            with self.assertRaises(ValueError):
                rule.project(self.view, self.records, bad)

    def test_immutable_reconstruction(self):
        original = deepcopy(self.view)
        result = rule.parse(self.data, '[["r",1,"preference"],["q",1,"constraint"]]')
        packet = rule.project(self.view, self.records, result)
        self.assertEqual(self.view, original)
        self.assertEqual(packet["decisions"][0], self.view["decisions"][0])
        links = packet["decisions"][1]["evidence"]
        self.assertEqual([e["source"] for e in links], ["p", "q", "r"])
        self.assertEqual([e["evidence"] for e in links], [m["text"] for m in self.records])
        self.assertEqual(links[1]["use"], "require")
        self.assertEqual(links[2]["use"], "use as a personal preference")


if __name__ == "__main__":
    unittest.main()
