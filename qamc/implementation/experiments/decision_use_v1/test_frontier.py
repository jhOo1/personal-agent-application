import unittest
import json

import frontier_run as f


class Dummy:
    def __init__(self):
        self.calls = []

    def ask(self, slot, stage, req):
        task = json.loads(req["messages"][1]["content"])
        assert set(task) == {"query", "current_context", "facts"}
        self.calls.append(slot)
        return json.dumps(dict(permit="related" in slot, reason="classification"))


class Extension(unittest.TestCase):
    def test_same_budget(self):
        a = dict(kind="preference", source="x")
        b = dict(a, source="y")
        c = dict(kind="constraint", source="same")
        task = dict(query="query", current_context="", facts=[])
        for edges, n in (([c], 0), ([a, c], 1), ([a, b, c], 2)):
            view = dict(assignment=task, decisions=[dict(evidence=edges)])
            client = Dummy()
            outputs, dense, labels = f.interventions(task, view, client)
            self.assertEqual(n > 1, dense)
            self.assertEqual(2 if n else 0, len(client.calls))
            self.assertEqual(outputs["related"], view)
            self.assertEqual(outputs["narrow"]["decisions"][0]["evidence"], [c])
            self.assertEqual(outputs["rank"], outputs["remove"])
            self.assertEqual(outputs["rank"] == view, n <= 1)

    def test_same_input_requires_same_output(self):
        row = dict(views=dict.fromkeys(f.ARMS[1:], "wire"), scores=dict.fromkeys(f.ARMS, 0),
                   answers=dict.fromkeys(f.ARMS, "answer"))
        self.assertEqual(set(f.check_grouping(row).values()), {0})
        row["answers"]["rank"] = "resampled"
        with self.assertRaises(ValueError):
            f.check_grouping(row)
