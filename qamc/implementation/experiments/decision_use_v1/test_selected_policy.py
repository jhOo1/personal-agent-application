"""Offline tests. No client contacts a model."""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import selected_policy as policy
from scope_permissions import Level, Permissions

api = policy.api
ROOT = Path(__file__).resolve().parents[5] / "qamc-private-runs" / "decision_use_v1"


class TestSelected(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Choose a venue.", current_context="", facts=[])
        self.records = [dict(memory_id="m", text="I prefer quiet places.")]
        self.state = api.incumbent.Incumbent("Original", "NATIVE_EMPTY", "BCA")

    def test_withdraw_and_stale_sources(self):
        with patch.object(api.incumbent.core, "action", return_value="reconsider"):
            a = policy.select(self.task, self.records, self.state)
            with self.assertRaises(ValueError):
                policy.select(self.task, [dict(self.records[0], role="private")], self.state)
        use, = a.uses
        for change in (dict(source="other"), dict(quote="New"), dict(purpose="Other")):
            with self.assertRaises(ValueError):
                replace(a, uses=(replace(use, **change),)).render()
        for bad in ([], self.records * 2, [dict(memory_id="n", text=use.quote)],
                    [dict(memory_id="m", text="New")]):
            with self.assertRaises(ValueError):
                a.render(bad)
        client = Mock()
        for level in (Level.INSPECT, Level.INACTIVE):
            limited = Permissions.from_action(a).limit("m", "choice", level)
            self.assertEqual(api.execute(client, "k", limited.editor(a), "Original"), "Original")
        client.ask.assert_not_called()

    def test_delegate(self):
        for path, state, records in (("compile", self.state, self.records),
                                     ("reconsider", replace(self.state, order="BAC"), self.records),
                                     ("reconsider", self.state, self.records * 2)):
            args = (Mock(), "k", self.task, records, state)
            with patch.object(api.incumbent.core, "action", return_value=path), patch.object(
                    api, "answer", return_value="old") as old:
                self.assertEqual(policy.answer(*args), "old")
                old.assert_called_once_with(*args)

    @unittest.skipUnless((ROOT / "assets/rp.zip").exists() and (ROOT / "trial").exists(),
                         "Private selected-direct inputs unavailable")
    def test_panel(self):
        import selected_direct as trial
        cases = trial.prepare(SimpleNamespace(out=ROOT / "trial", assets=ROOT / "assets"))
        states = dict(trial.load("priority"))
        states.update({r["label"]: r for r in trial.load("intent")["rows"]})
        self.assertEqual(len(cases), 62)
        for key, (expected, *_) in cases.items():
            with self.subTest(key=key):
                body = json.loads(expected["messages"][1]["content"])
                task, records = body["assignment"], body["records"]
                row = states[key]
                state = api.incumbent.Incumbent("Original", row["action"], row["order"])
                a = policy.select(task, records, state)
                self.assertIsNotNone(a)
                self.assertEqual(json.dumps(a.render(records)), json.dumps(expected))
                client = Mock()
                client.ask.return_value = "Reply"
                self.assertEqual(policy.answer(client, key, task, records, state), "Reply")
                client.ask.assert_called_once_with(trial.NAME + "/write/" + key, "Write-exclusion", expected)
                self.assertEqual(json.dumps(client.ask.call_args.args[2]), json.dumps(expected))
