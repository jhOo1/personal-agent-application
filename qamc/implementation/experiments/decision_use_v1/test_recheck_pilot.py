import json
from collections import Counter
import unittest

import recheck_pilot as pilot
import recheck_scope as scope
from scope_permissions import Level, Permissions


def body(request):
    return json.loads(request["messages"][1]["content"])


class TestChangeOfBrief(unittest.TestCase):
    def test_opposite_histories(self):
        self.assertEqual(len(pilot.roster()), 64)
        counts = Counter()
        for topic in range(16):
            for family in range(2):
                (a, h), g = pilot.make_case(topic, family, 0)
                (a2, h2), g2 = pilot.make_case(topic, family, 1)
                self.assertEqual((a.task, a.draft), (a2.task, a2.draft))
                self.assertNotEqual(h, h2)
                for j, key in enumerate(pilot.FIELDS):
                    self.assertEqual(g["expected"][key] == g2["expected"][key], j == g["other"])
                counts[family, g["other"], g["expected"][pilot.FIELDS[g["other"]]] == "ASK"] += 1
        self.assertEqual(set(counts.values()), {4})
        self.assertEqual(len(counts), 8)

    def test_locality(self):
        (a, records), _ = pilot.make_case(2, 1, 1)
        pre = Permissions.from_action(a)
        post = scope.narrow(a, pre, "[1]")
        self.assertEqual(post.level("m1", 0), Level.INSPECT)
        inputs = {k:body(v) for k,v in pilot.writers(a, records, pre, post).items()}
        self.assertEqual(set(inputs), set(pilot.ARMS))
        for data in inputs.values():
            self.assertEqual(a.draft, data["draft"])
            self.assertEqual(a.task, data["assignment"])
            self.assertNotIn("expected", data)
        self.assertEqual(inputs["direct"]["records"], records)
        self.assertEqual(inputs["retain"]["decisions"][1], inputs["local"]["decisions"][1])
        self.assertEqual(inputs["drop"]["decisions"][0], inputs["local"]["decisions"][0])
        self.assertNotIn(records[0]["text"], json.dumps(inputs["drop"]))
        self.assertEqual([len(d["evidence"]) for d in inputs["local"]["decisions"]], [0,1])
        for text in ("[-1]", "[2]", "[1,1]", "[true]", "A", "{}"):
            with self.assertRaises(ValueError):
                scope.narrow(a, pre, text)
        masked = post.limit("m1", 1, Level.INACTIVE)
        review = body(scope.review_request(a, masked))
        self.assertEqual(len(review["proposed"]), 1)
        self.assertFalse(scope.narrow(a, masked, "[0]").editor(a).uses)
        self.assertIsNone(scope.review_request(a, masked.limit("m1", 0, Level.INACTIVE)))

    def test_code(self):
        self.assertEqual(pilot.decode("EAST=ASK WEST=B"), {"EAST":"ASK", "WEST":"B"})
        for bad in ("", "EAST=A EAST=B", "EAST=BA WEST=C", "EAST=A WEST=B WEST=A", "EAST=A"):
            self.assertFalse(pilot.decode(bad))


if __name__ == "__main__":
    unittest.main()
