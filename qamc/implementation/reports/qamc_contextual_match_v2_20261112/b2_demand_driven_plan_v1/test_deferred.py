import json
import unittest

import deferred
from generate import generate as eager


class SchedulingTest(unittest.TestCase):
    def test_native_empty_and_grounded_empty_take_different_paths(self):
        for facts, expected_stages in (
            ([], ["ExtensionRoute", "Writer"]),
            (["The meeting starts at 4."], ["ExtensionRoute", "ExtensionPlan", "Writer"]),
        ):
            task = {"query": "Draft an invitation.", "current_context": "", "facts": facts}
            logs = []
            results = []
            for fn in (eager, deferred.generate):
                log = {}
                def respond(stage, wire):
                    log[stage] = wire
                    values = {"ExtensionRoute": '{"active":[]}', "ExtensionPlan": "malformed",
                              "Writer": "Welcome."}
                    return {"status": "OK", "answer": values[stage]}
                results.append(fn(task, [], respond))
                logs.append(log)
            self.assertEqual(list(logs[1]), expected_stages)
            self.assertEqual(logs[0]["Writer"], logs[1]["Writer"])
            self.assertEqual(results[0]["answer"], results[1]["answer"])
            if facts:
                self.assertEqual(results[1]["statuses"]["ExtensionPlan"], "INVALID_CONTROL")
                payload = json.loads(logs[1]["Writer"]["messages"][1]["content"])
                self.assertEqual(payload["task"]["facts"], facts)
            else:
                self.assertNotIn("ExtensionPlan", results[1]["statuses"])


if __name__ == "__main__":
    unittest.main()
