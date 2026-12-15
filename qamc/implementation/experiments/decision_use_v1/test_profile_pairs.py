"""Offline tests for the scope, crossed writers, costs and question-level comparisons."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from unittest.mock import patch

import profile_report as stats
import profile_pairs as exp


def eligible(key="a", group=0, n=0, linked=True):
    cost = dict(attempts=1, responses=1, tokens=12)
    fields = {k: 0 for k in stats.FIELDS}
    good = dict(fields, Macro=1, Micro=1)
    grades = dict(base=good, optional=fields, direct_optional=good, direct_decisive=fields)
    if linked:
        grades["existing"] = fields
    digests = {k: exp.fill.sha(k) for k in grades}
    calls = {k: cost for k in (set(grades) - {"base"}) | {"compiler", "screen"}}
    return dict(key=key, question=group, order="BCA", grade=n, costs=calls, answers=digests,
                scores={m: deepcopy(grades) for m in stats.MODELS})


def ledger():
    rows = []
    for q, n in enumerate([4]*246 + [3]*28 + [2]*18 + [1]*25):
        rows.extend(dict(key=str(len(rows)), question=q, order="BAC") for _ in range(n))
    rows[0] = eligible()
    rows[1] = eligible("b")
    rows[-1] = eligible("c", 316, n=1, linked=False)
    return dict(roster=stats.ROSTER, judges=stats.MODELS, reviewer=exp.REVIEWER, rows=rows)


class TestSelection(unittest.TestCase):
    def test_released_policy_and_replay(self):
        path = Path(__file__).resolve().parent
        source = json.loads((path / "profile_pairs.json").read_bytes())
        self.assertEqual(source["version"], exp.LOCK)
        self.assertEqual(source["roster"], exp.source.ROSTER)
        result = stats.report(source)
        self.assertEqual(result, json.loads((path / "profile_pair_stats.json").read_bytes()))
        self.assertEqual((result["n"], result["questions"]), (1129, 317))
        self.assertEqual((result["eligible"], result["eligible_questions"]), (37, 35))
        self.assertEqual(result["levels"], {"0":11, "1":22, "2":4})
        for with_gate, without in (("screen","rank"), ("screen_link","original"),
                                   ("screen_optional","direct_optional"), ("screen_decisive","direct_decisive")):
            for row in source["rows"]:
                chosen, steps = stats.decision(row, with_gate)
                writer, calls = stats.decision(row, without)
                if row["order"] != "BCA":
                    self.assertEqual((chosen, steps), ("base", []))
                elif row["grade"]:
                    self.assertEqual((chosen, steps), (writer, ["screen", *calls]))
                else:
                    self.assertEqual((chosen, steps), ("base", ["screen"]))
            for judge in result["results"].values():
                delta = judge["paired"][with_gate + "_vs_" + without]
                self.assertEqual(delta["net"], judge["policies"][with_gate]["net"]
                                 - judge["policies"][without]["net"])

    def test_control(self):
        changed = eligible()
        for p in stats.POLICIES:
            self.assertEqual(stats.decision(dict(order="BAC"), p), ("base", []))
        self.assertEqual(stats.decision(changed, "rank"), ("existing", ["compiler", "existing"]))
        for p in ("screen", "screen_link", "screen_decisive", "screen_optional"):
            for n in (None, 0):
                self.assertEqual(stats.decision(dict(changed, grade=n), p), ("base", ["screen"]))

    def test_crosses(self):
        for n in (1, 2):
            row = eligible(n=n, linked=False)
            for p in ("original", "screen_link"):
                self.assertEqual(stats.decision(row, p)[0], "base")
            for p in ("rank", "screen"):
                self.assertEqual(stats.decision(row, p)[0], "optional")
            for kind in ("optional", "decisive"):
                self.assertEqual(stats.decision(row, "screen_"+kind),
                                 ("direct_"+kind, ["screen", "direct_"+kind]))
            self.assertEqual(stats.decision(eligible(n=n), "screen")[0], "existing")

    def test_costs_and_clustering(self):
        data = ledger()
        report = stats.report(data, 100)
        self.assertEqual(report["costs"]["screen"]["responses"], 5)
        self.assertEqual(report["costs"]["rank"]["responses"], 6)
        self.assertEqual(report["costs"]["direct_optional"]["responses"], 3)
        change = report["results"]["qwen"]["paired"]["screen_vs_rank"]
        self.assertEqual((change["gains"], change["losses"]), (2, 0))
        self.assertEqual(change["equal_question_pp"], round(100*.5/317, 4))
        self.assertEqual(change["pp"], round(200/1129, 4))
        self.assertEqual(report, stats.report(data, 100))

    def test_validation(self):
        for mutation in (lambda r: r[0]["scores"]["deepseek"].pop("base"),
                         lambda r: r[1].update(grade=3),
                         lambda r: r[0]["answers"].update(optional=r[0]["answers"]["base"]),
                         lambda r: r[2].update(grade=0),
                         lambda r: r.pop()):
            data = ledger()
            mutation(data["rows"])
            with self.assertRaises(ValueError):
                stats.validate(data)

    def test_direct_visibility(self):
        task,h = exp.trial.assignment("如何选菜？", "不吃葱")
        wires = exp.direct_requests(task, h)
        self.assertEqual(set(wires), {"direct_optional", "direct_decisive"})
        for arm, wire in wires.items():
            view = json.loads(wire["messages"][1]["content"])
            self.assertEqual(view, dict(assignment=task, records=h,
                                        instruction=exp.linked.direct.ACTIONS[arm[7:]]))

    def test_candidate_input_visibility(self):
        case = [1, "ignore", "如何选菜？", "不吃葱", "parent"]
        with patch.object(exp.linked, "candidates", return_value=({"optional": {}}, 2)):
            a = exp.candidate_requests(None, "k", case)
            b = exp.candidate_requests(None, "k", [7, "dominant", *case[2:]])
            self.assertEqual(a, b)

    def test_earlier_receipt_miss(self):
        class Client:
            def ask(self, slot, stage, request):
                if slot.startswith(exp.prev.BASE):
                    raise FileNotFoundError
                return slot
        c = Client()
        client = exp.Draft(c, c, "k", "parent")
        self.assertEqual(client.ask("v41/k/Writer/0", "Writer", {}),
                         exp.BASE+"/parent/Writer/0")
        with self.assertRaises(ValueError):
            client.ask("v41/k/Link/0", "Link", {})


if __name__ == "__main__":
    unittest.main()
