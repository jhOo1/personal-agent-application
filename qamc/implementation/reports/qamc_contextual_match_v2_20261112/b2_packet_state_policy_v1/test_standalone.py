"""Exercise the public one-task pipe in isolation, without a network model or research data."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class PortableGenerator(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ("serve.py", "generate.py", "runtime_core.py", "runtime_prompts.json"):
            shutil.copy(HERE / name, self.root / name)

    def exercise(self, inputs, responder):
        env = dict(os.environ, PYTHONPATH="", PYTHONDONTWRITEBYTECODE="1")
        stages = []
        with subprocess.Popen([sys.executable, "-B", "serve.py"], cwd=self.root, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True) as proc:
            def send(data):
                proc.stdin.write(json.dumps(data) + "\n")
                proc.stdin.flush()
            send(inputs)
            final = None
            for line in proc.stdout:
                message = json.loads(line)
                if "result" in message:
                    final = message["result"]
                    break
                stage = message["stage"]
                self.assertEqual(message["request"]["model"], "qwen3.8-flash")
                stages.append(stage)
                send(responder(message))
            proc.stdin.close()
            code = proc.wait(timeout=15)
            error = proc.stderr.read()
        return final, stages, code, error

    def test_empty_history_can_recover_from_bad_plan_and_route(self):
        task = {"query": "Write a greeting.", "facts": [], "current_context": ""}
        def responder(message):
            stage = message["stage"]
            if stage == "Writer":
                self.assertIn(task["query"], message["request"]["messages"][1]["content"])
            return {"stage": stage, "request_sha256": message["request_sha256"], "status": "OK",
                    "answer": "Hello!" if stage == "Writer" else "malformed control"}
        result, stages, code, error = self.exercise({"task": task, "sources": []}, responder)
        self.assertEqual(code, 0, error)
        self.assertEqual(stages, ["ExtensionPlan", "ExtensionRoute", "Writer"])
        self.assertEqual((result["action"], result["answer"]), ("EMPTY_NATIVE", "Hello!"))
        self.assertEqual(result["statuses"]["ExtensionRoute"], "INVALID_CONTROL")

    def test_unknown_writer_delivery_preserves_first_draw(self):
        task = {"query": "Write a greeting.", "facts": [], "current_context": ""}
        def respond(message):
            writer = message["stage"] == "Writer"
            return {"stage": message["stage"], "request_sha256": message["request_sha256"],
                    "status": "UNKNOWN_DELIVERY" if writer else "OK",
                    "answer": None if writer else "malformed control"}
        result, stages, code, error = self.exercise({"task": task, "sources": []}, respond)
        self.assertEqual(code, 0, error)
        self.assertEqual(stages.count("Writer"), 1)
        self.assertEqual(result["statuses"]["Writer"], "UNKNOWN_DELIVERY")
        self.assertEqual((result["status"], result["answer"]), ("UNKNOWN_DELIVERY", None))

    def test_receipt_for_different_request_is_rejected(self):
        task = {"query": "Write a greeting.", "facts": [], "current_context": ""}
        final, stages, code, error = self.exercise({"task": task, "sources": []},
            lambda m: {"stage": m["stage"], "request_sha256": "wrong", "status": "OK", "answer": "{}"})
        self.assertIsNone(final)
        self.assertEqual(stages, ["ExtensionPlan"])
        self.assertNotEqual(code, 0)
        self.assertIn("Receipt does not match", error)

    def test_reader_votes_control_visibility_without_reselecting_sources(self):
        task = {"query": "Suggest a way to organize my notebook.", "current_context": "", "facts": []}
        sources = [{"memory_id": "tabs", "text": "I use colored dividers."},
                   {"memory_id": "other", "text": "I used a red lamp last year."}]
        plan = {"deliverable": "Offer a filing system.", "requirements": [],
                "open_decisions": ["How to label sections"], "delivery_checks": []}

        def ranks(first, second):
            return {"rankings": [{"memory_id": source["memory_id"], "order": order}
                                 for source, order in zip(sources, (first, second))]}

        admitted = ranks("CBA", "ABC")
        withdraw = ranks("BAC", "ABC")
        other_only = ranks("BAC", "CBA")
        incomplete = {"rankings": admitted["rankings"][:1]}
        cases = [
            ("withdraw both", withdraw, withdraw, "CLOSE"),
            ("first reader retains", admitted, withdraw, "KEEP"),
            ("second reader retains", withdraw, admitted, "KEEP"),
            ("vote on a source outside the packet", withdraw, other_only, "KEEP"),
            ("one incomplete ranking", admitted, incomplete, "MISSING"),
        ]
        for label, ipe, mle, action in cases:
            with self.subTest(label=label):
                def respond(msg):
                    stage = msg["stage"]
                    raw = msg["request"]["messages"][1]["content"]
                    payload = json.loads(raw)
                    if stage == "ExtensionPlan":
                        self.assertEqual(payload, {"task": task})
                        answer = plan
                    elif stage == "ExtensionRoute":
                        answer = {"active": ["influence"]}
                    elif stage == "PacketPreparation":
                        answer = {"influence": admitted}
                    elif stage in ("IPE", "MLE"):
                        observed = [(m["memory_id"], m["text"]) for m in payload["memories"]]
                        self.assertEqual(observed, [(s["memory_id"], s["text"]) for s in sources])
                        answer = ipe if stage == "IPE" else mle
                    else:
                        self.assertEqual(stage, "Writer")
                        self.assertEqual(payload["task"], task)
                        self.assertEqual(payload["task_expert"], plan)
                        self.assertEqual(payload["history"], sources[:1] if action == "KEEP" else [])
                        self.assertEqual(payload["uses"]["influence"]["positions"],
                                         {"tabs": "C"} if action == "KEEP" else {})
                        answer = "Use labeled notebook sections."
                    return {"stage": stage, "request_sha256": msg["request_sha256"], "status": "OK",
                            "answer": answer if isinstance(answer, str) else json.dumps(answer)}

                result, stages, code, error = self.exercise({"task": task, "sources": sources}, respond)
                self.assertEqual(code, 0, error)
                expected = ["ExtensionPlan", "ExtensionRoute", "PacketPreparation", "IPE", "MLE"]
                self.assertEqual(stages, expected if action == "MISSING" else [*expected, "Writer"])
                self.assertEqual(result["action"], action)
                self.assertEqual(result["status"], "INVALID_FULL_RANK" if action == "MISSING" else "OK")
                self.assertEqual(result["answer"], None if action == "MISSING" else "Use labeled notebook sections.")

    def test_metadata_cannot_be_forwarded_as_task_fields(self):
        task = {"query": "Write a greeting.", "facts": [], "current_context": "", "benchmark": "leak"}
        final, stages, code, error = self.exercise({"task": task, "sources": []}, self.fail)
        self.assertIsNone(final)
        self.assertFalse(stages)
        self.assertNotEqual(code, 0)
        self.assertIn("public task", error)


if __name__ == "__main__":
    unittest.main()
