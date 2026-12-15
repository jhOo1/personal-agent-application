"""A proposed use may only move an eligible, empty decision."""
import copy
import json
import unittest

import disputed_use as repair
import disputed_results as scores


class Use(unittest.TestCase):
    def test_reassembly(self):
        data=scores.load("disputed")
        self.assertEqual(scores.report(data), scores.load("disputed_stats"))
        data["rows"].pop("12-0-joint")
        with self.assertRaisesRegex(ValueError, "intervention set"):
            scores.report(data)

    def test_fallback_cannot_choose_a_redraw(self):
        data=scores.load("disputed")
        row=data["rows"]["13-0-joint"]
        row["hashes"]["policy"]=row["hashes"]["all"]
        with self.assertRaisesRegex(ValueError,"Wrong fallback"):
            scores.report(data)

    def setUp(self):
        base = repair.binding.base
        self.task = {"query": "Which should I buy? Which is more popular?"}
        self.plan = base.plan(self.task,json.dumps([
            dict(kind="choice",anchor="Which should I buy?"),
            dict(kind="independent",anchor="Which is more popular?")]))
        self.records = [dict(memory_id="s",text="I like tea. I think tea sells better.")]
        self.aspects = [dict(index=0,owner="$user",kind="view",aspect="usual drink")]
        self.links = [dict(id="s",kind="preference",d=0,quote="I like tea."),
                      dict(id="s",kind="view",d=1,quote="I think tea sells better."),
                      dict(id="s",kind="preference",d=1,quote="I like tea.")]
        view = base.project(self.task,self.plan,[],set())
        self.spec = repair.original.Plan("compile",repair.wire(base.WRITE,view,8192),view)

    def dispute(self):
        return repair.identify(self.spec,self.aspects,self.plan,self.links,self.records)

    def test_move_only_one_quote(self):
        before = copy.deepcopy(self.spec)
        case = self.dispute()
        self.assertEqual(case.links, self.links[:1])
        self.assertEqual(case.project([]), self.spec.writer)
        moved = case.project([0])
        controlled = json.loads(moved["messages"][1]["content"])
        self.assertEqual(controlled["decisions"][1],self.spec.view["decisions"][1])
        self.assertEqual(controlled["decisions"][0]["evidence"][0]["evidence"],"I like tea.")
        self.assertNotIn("sells better",str(moved))
        self.assertEqual(self.spec,before)

    def test_keep_empty_or_compatible_aspects(self):
        self.aspects[0]["kind"]="preference"
        self.assertIsNone(self.dispute())
        self.aspects=[]
        self.assertIsNone(self.dispute())

    def test_never_replace_existing_evidence(self):
        self.spec.view["decisions"][0]["evidence"]=[dict(source="s")]
        self.assertIsNone(self.dispute())

    def test_untrusted_indices_and_stale_quotes(self):
        case = self.dispute()
        for text in ("[[-1,0]]","[[0,true]]","[[0,1]]","[[false,0]]","[[1,0]]",
                     "[[0,0],[0,0]]","[[0,0,1]]","{}"):
            with self.assertRaises(ValueError):
                case.parse(text)
        self.assertEqual(case.parse("[[0,0]]"), [(0,0)])
        with self.assertRaises(ValueError):
            case.project([2])
        self.records[0]["text"]="I like coffee."
        with self.assertRaises(ValueError):
            self.dispute()

    def test_no_extra_reader_requests(self):
        class Client:
            def ask(self,*args):
                return "first"
        j=repair.Capture(Client())
        self.assertEqual(j.ask("a","Plan",{}),"first")
        j.sealed=True
        self.assertEqual(j.ask("a","Plan",{}),"first")
        with self.assertRaises(ValueError):
            j.ask("b","Plan",{})

    def test_truncation_cannot_turn_into_an_extra_call(self):
        class Client:
            def ask(self,*args):
                raise repair.b.fill.Interrupted("Truncated input")
        log=repair.Capture(Client())
        for phase in (False,True):
            log.sealed=phase
            with self.assertRaises(repair.b.fill.Interrupted):
                log.ask("a","Link",{"max_tokens":4096})
