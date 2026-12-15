"""Question provenance, information isolation, paired fallbacks and replays."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"src"))
from qamc import missing_detail as rule
from qamc import question_format as fmt
import inquiry_results as analysis


class PersonalDetails(unittest.TestCase):
    def setUp(self):
        self.view = dict(assignment=dict(query="Plan our club dinner"),
                         decisions=[dict(index=0,kind="independent",evidence=[]),
                                    dict(index=1,kind="personal",evidence=[
                                        dict(source="s",evidence="I picked an outdoor venue")])])
        self.records = [dict(memory_id="s", text="I picked an outdoor venue"),
                        dict(memory_id="t", text="Our venue closes at nine")]
        self.items = rule.questions(self.view, '[[1,"outdoor venue","When does it close?"]]')

    def test_bound_questions(self):
        self.assertNotIn("closes at nine", json.dumps(rule.inquiry(self.view)))
        for r in ('[[0,"club","Who is there?"]]', '[[true,"club","Where is it?"]]',
                  '[[1,"nine","Who arrives?"]]', '[[1,"club","a"],[1,"club","a"]]'):
            with self.assertRaises(ValueError):
                rule.questions(self.view, r)
        with self.assertRaises(ValueError):
            rule.lookup(self.view, self.records, [], specific=False)

    def test_single_change(self):
        prompt, specific = rule.lookup(self.view, self.records, self.items, specific=True)
        control, generic = rule.lookup(self.view, self.records, self.items, specific=False)
        self.assertEqual(prompt, control)
        self.assertEqual(generic, dict(specific, questions=[dict(self.items[0],question=rule.GENERIC)]))
        links = rule.answers(specific, '[["t",0,"constraint"]]')
        self.assertEqual(links, {"t":(1,"constraint")})
        out = rule.project(self.view, self.records, links)
        self.assertEqual(out["decisions"][0], self.view["decisions"][0])
        self.assertNotIn("When does it close", json.dumps(out))
        self.assertEqual(out["decisions"][1]["evidence"][-1]["evidence"], self.records[1]["text"])
        for r in ('[["t",1,"constraint"]]','[["t",false,"constraint"]]','[["s",0,"constraint"]]'):
            with self.assertRaises(ValueError):
                rule.answers(specific,r)

    def test_equivalent_question_only(self):
        item = ["1","outdoor venue","When does it close?"]
        named = dict(index=1, anchor=item[1], question=item[2])
        for payload in (item, [item], named, [named]):
            self.assertEqual(fmt.questions(self.view,json.dumps(payload)), self.items)
        data = rule.lookup(self.view, self.records, self.items, specific=True)[1]
        self.assertEqual(fmt.answers(data, '["t","0","constraint"]'), {"t":(1,"constraint")})
        for text in ('[1,"outdoor venue","missing bracket"', '[1,"outside","What time?"]',
                     '["01","club","When?"]','[true,"club","When?"]',
                     '{"index":1,"anchor":"club","question":"When?","answer":"noon"}',
                     '{"index":0,"index":1,"anchor":"club","question":"When?"}'):
            with self.assertRaises(ValueError):
                fmt.questions(self.view,text)
        with self.assertRaises(ValueError):
            fmt.answers(data, '["s","0","constraint"]')

    def test_no_question_no_change(self):
        empty = dict.fromkeys(analysis.READS, 0)
        data = dict(version=analysis.LOCK, rows={
            k:dict(questions=0, closed=r["closed"], same=True, valid=dict.fromkeys(analysis.READS,False),
                   added=empty, unproposed=empty, scores={})
            for k,r in analysis.load("personal")["rows"].items()})
        out = analysis.report(data,intervals=False)
        self.assertFalse(out["advance"])
        self.assertEqual(out["scores"]["specific_only"]["passes"], [199,176,93])
        self.assertEqual(out["advice"]["specific"]["Macro"], 470)
        row = next(iter(data["rows"].values()))
        row["valid"]["specific"] = True
        with self.assertRaises((AssertionError,ValueError)):
            analysis.accounting(data)


if __name__ == "__main__":
    unittest.main()
