import unittest
import paired_jobs

from qamc import source_exception as rule
import exception_results as stats


class LocalException(unittest.TestCase):
    def setUp(self):
        self.history = [{"memory_id":s,"text":s+" text"} for s in ("a","b")]
        self.first = dict(source="a", evidence="a text", use="background")
        self.packet = dict(assignment={"query":"What works?"}, decisions=[
            dict(index=0, evidence=[self.first]), dict(index=1, evidence=[dict(self.first, use="choose")])])

    def test_shared_provenance(self):
        for action in rule.EMPTY:
            a = rule.alternatives(action,self.packet,self.history)
            self.assertEqual(a["single"], self.packet)
            self.assertIsNone(a["one_record"])
            self.assertEqual(a["any_source"], a["fixed_one"])
            self.assertEqual(len(a["plan"]["decisions"]),2)
            self.assertFalse(rule.sources(a["plan"]))

    def test_conflict(self):
        self.packet["decisions"][0]["evidence"].append(dict(source="b",evidence="b text"))
        arms = rule.alternatives("NATIVE_EMPTY", self.packet,self.history)
        self.assertIsNone(arms["single"])
        self.assertIsNone(arms["plan"])
        self.assertEqual(len(rule.sources(arms["fixed_one"])),1)
        self.assertEqual(len(rule.sources(arms["any_source"])),2)

    def test_cannot_change_open_answer(self):
        self.assertIsNone(rule.exception("NATIVE_OPEN",self.packet))
        with self.assertRaises(ValueError):
            rule.alternatives("KEEP",self.packet,self.history)

    def test_no_record_and_bad_quote(self):
        empty = rule.retain(self.packet,set())
        self.assertEqual(rule.alternatives("EMPTY_NATIVE",empty,self.history),{})
        self.first["evidence"] = "different"
        with self.assertRaises(ValueError):
            rule.alternatives("EMPTY_NATIVE",self.packet,self.history)


class RestoreLedger(unittest.TestCase):
    def test_denial_and_matching_input(self):
        row = dict(positions=3, used=1, denied=True,
                   scores={a: dict.fromkeys(stats.FIELDS, 0) for a in stats.ARMS},
                   groups=dict(v41=0, single=2, any_source=2, fixed_one=2, one_record=0, plan=1))
        stats.check_row(row)
        with self.assertRaises(ValueError):
            stats.check_row(dict(row, denied=False))
        with self.assertRaises(ValueError):
            stats.check_row(dict(row, groups=dict(row["groups"], one_record=2)))
        row["scores"]["fixed_one"]["Judge"] = 2
        with self.assertRaises(ValueError):
            stats.check_row(row)

    def test_several_sources_and_no_source(self):
        row = dict(positions=3, used=2, denied=True,
                   scores={a: dict.fromkeys(stats.FIELDS, 0) for a in stats.ARMS},
                   groups=dict(v41=0, single=0, any_source=1, fixed_one=2, one_record=0, plan=0))
        stats.check_row(row)
        with self.assertRaises(ValueError):
            stats.check_row(dict(row, used=0))
        stats.check_row(dict(row, used=0, denied=False, groups=dict.fromkeys(stats.ARMS, 0)))
