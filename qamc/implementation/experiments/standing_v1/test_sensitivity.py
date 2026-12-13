"""Synthetic-only checks. No data root or collection process required."""
import ast
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import sensitivity as audit


class TestSensitivity(unittest.TestCase):
    def test_other_member_of_group_repeats_selected_text(self):
        h = audit.data.sha
        a, b, c = sorted("abc", key=lambda x: h(("qamc-stand-g1|" + x).encode()))
        e, f = sorted("ef", key=lambda x: h(("qamc-stand-e1|" + x).encode()))
        def row(g, i, t):
            return dict(metadata=dict(dialogue_id=g), example_id=i, user_utterance=t)
        test = [row(a, "1", "duplicate"), row(b, e, "new"), row(b, f, " DUPLICATE "),
                row(c, "3", "other")]
        selected, result = audit.sampling([], test, 2)
        self.assertEqual(selected, [test[0], test[3]])
        self.assertEqual(result["skipped_only_for_other_group_member"], 1)
        self.assertEqual(result["common_examples"], 1)
        _, result = audit.sampling([row("old", "x", "New")], test, 2)
        self.assertTrue(result["same_ordered_sample"])

    def test_symmetric_parser(self):
        # Load only the frozen parse_lines definition, without importing the client.
        path = Path(__file__).with_name("sample_run.py")
        fn, = [node for node in ast.parse(path.read_bytes()).body
               if isinstance(node, ast.FunctionDef) and node.name == "parse_lines"]
        ns = {}
        exec(compile(ast.Module([fn], []), "<pure parser>", "exec"), ns)
        line = 'GetDemo(x="two,,, words")'
        refs = [["```python", "  " + line, "```"], [line, line]]
        result = audit.syntax_check(refs, [{"compiled": [line]}, {"compiled": [line]}],
                                    ns["parse_lines"])
        self.assertEqual(result["gold_changed"], 1)
        self.assertEqual(result["arms"]["compiled"], dict(frozen=0, symmetric=1, gained=1, lost=0))
        self.assertEqual(result["symmetric_primary"]["wins"], 1)

    def test_no_gate_and_row_error(self):
        def fake(ns, name, gold, pred):
            if name == "taps" and pred:
                raise AssertionError
            return {name + "_error": None, name + "_exact": int(bool(pred)),
                    name + "_f1": float(bool(pred))}
        with patch.object(audit.native, "_one", fake):
            out = audit.author_check([["GetDemo()"]], [{"full": ["malformed"]}], ({}, {}))
        self.assertEqual(out["full"]["nonempty_suppressed"], 1)
        self.assertEqual(out["full"]["nlsi"]["gated"]["exact"], 0)
        self.assertEqual(out["full"]["nlsi"]["ungated"]["exact"], 1)
        self.assertEqual(out["full"]["taps"]["ungated"]["valid"], 0)

    def test_writer_fields(self):
        example = dict(question="task", history=["unused", "selected"])
        packet = dict(task=dict(query="task", facts=[], current_context=""), task_expert=None,
                      history=[dict(memory_id="M1", text="selected")], uses={})
        def verify():
            wire = dict(model="fixture", temperature=0, max_tokens=8192, messages=[
                dict(role="system", content="common"), dict(role="user", content=json.dumps(packet))])
            audit.check_writer(wire, "common", example, [1], None, False)
        verify()
        packet["uses"] = {"expression": {}}
        with self.assertRaises(audit.AuditError):
            verify()
        packet["uses"] = {}
        packet["gold"] = []
        with self.assertRaises(audit.AuditError):
            verify()


if __name__ == "__main__":
    unittest.main()
