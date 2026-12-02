"""Public paired-runner transport check in a clean directory with synthetic responses."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class PairedPipe(unittest.TestCase):
    def test_shared_writer_failure_and_distinct_empty_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            for filename in ("serve.py", "generate.py", "runtime_core.py", "runtime_prompts.json",
                             "controls.py", "compare_generators.py"):
                shutil.copy(Path(__file__).with_name(filename), tmp)
            self.run_pipe(tmp)

    def run_pipe(self, tmp):
        env = dict(os.environ, PYTHONPATH="", PYTHONDONTWRITEBYTECODE="1")
        with subprocess.Popen([sys.executable, "-B", "compare_generators.py"], cwd=tmp, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True) as proc:
            def send(value):
                proc.stdin.write(json.dumps(value) + "\n")
                proc.stdin.flush()
            send({"task": {"query": "Write a greeting.", "facts": [], "current_context": ""}, "sources": []})
            seen = set()
            for line in proc.stdout:
                msg = json.loads(line)
                if "result" in msg:
                    break
                key = msg["stage"], msg["request_sha256"]
                self.assertNotIn(key, seen)
                seen.add(key)
                response = {"stage": key[0], "request_sha256": key[1], "status": "OK", "answer": "bad control"}
                if key[0] == "Writer":
                    if msg["request"]["max_tokens"] == 4096:
                        response["answer"] = "Hello!"
                    else:
                        response.update(status="FAILED_DELIVERY_UNKNOWN", answer=None)
                send(response)
            proc.stdin.close()
            self.assertEqual(proc.wait(timeout=20), 0, proc.stderr.read())
        result = msg["result"]
        self.assertEqual(result["distinct_requests"], len(seen))
        self.assertEqual(len(seen), 4)  # one plan, one route and two distinct writers
        methods = result["methods"]
        self.assertEqual(methods["CONSENSUS_EMPTY_NATIVE"]["answer"], "Hello!")
        for method in ("GENERAL_ONE", "STATIC_ALL"):
            self.assertEqual(methods[method]["status"], "FAILED_DELIVERY_UNKNOWN")
            self.assertIsNone(methods[method]["answer"])
        self.assertNotIn("ExtensionRoute", result["bindings"]["STATIC_ALL"])
        self.assertEqual(result["bindings"]["GENERAL_ONE"]["Writer"], result["bindings"]["STATIC_ALL"]["Writer"])


if __name__ == "__main__":
    unittest.main()
