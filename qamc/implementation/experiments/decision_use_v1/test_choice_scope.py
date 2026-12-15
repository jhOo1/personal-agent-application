import json
from types import SimpleNamespace
import unittest

import choice_scope as s


class Reader:
    def __init__(self, who="$user", select=0):
        self.calls = []
        self.who = who
        self.select = select

    def ask(self, slot, stage, request):
        self.calls.append(json.loads(request["messages"][1]["content"]))
        if stage == "Aspects":
            return json.dumps([dict(owner=self.who,kind="preference",aspect="drink")])
        return json.dumps([[self.select,0]])


class FocusTest(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Choose tea for me. What sells best?", facts=["same cost"])
        self.decisions = [dict(index=0, anchor="Choose tea for me.",kind="choice"),
                          dict(index=1, anchor="What sells best?",kind="independent")]
        self.case = SimpleNamespace(
            task=self.task, decisions=self.decisions, aspects=[dict(owner="$user")],
            links=[dict(d=0,kind="preference",quote="I like tea."),
                   dict(d=1,kind="preference",quote="I like tea."),
                   dict(d=0,kind="situation",quote="I am a teacher.")])

    def test_hide_only_from_first_read(self):
        for name in s.ARMS:
            c = Reader()
            self.assertEqual(s.read(c,"slot",self.case,name)["allowed"],[0])
            first, second = c.calls
            self.assertEqual(first["facts"],self.task["facts"])
            self.assertEqual(first["query"],self.task["query"] if name=="whole" else "Choose tea for me.")
            self.assertEqual(second["assignment"], self.task)
            self.assertEqual([link["index"] for link in second["links"]],[0])

    def test_bad_link_foreign_owner_or_unanchored_question(self):
        self.assertTrue(s.read(Reader(select=2),"slot",self.case,"whole")["invalid"])
        c = Reader("me")
        self.assertFalse(s.read(c,"slot",self.case,"local")["allowed"])
        self.assertEqual(len(c.calls),1)
        self.decisions[0]["anchor"] = "Invented!"
        with self.assertRaises(ValueError):
            s.assignment(self.task,self.decisions,"local")

    def test_same_records_wrong_beneficiary(self):
        self.assertEqual(s.candidates(self.case),[0])
        self.case.aspects[0]["owner"] = "client"
        self.assertEqual(s.candidates(self.case),[])
