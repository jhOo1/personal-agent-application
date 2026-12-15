"""Reject broken pairings and verify question-level rather than profile-level estimates."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commission_results as writing
import message_results as messages
import tastes_results as taste


class LedgerChecks(unittest.TestCase):
    def test_mandatory_pairs(self):
        source = writing.load("commission")
        writing.evaluate(source)
        key = next(k for k, v in source["rows"].items() if v["same"]["blank"])
        damaged = deepcopy(source)
        damaged["rows"][key]["scores"]["blank"] = 2 if source["rows"][key]["scores"]["blank"] == 1 else 1
        with self.assertRaises(ValueError):
            writing.roster(damaged)
        source["rows"].pop(key)
        with self.assertRaises(ValueError):
            writing.roster(source)

    def test_empty_factorial(self):
        rows = writing.load("commission")["rows"]
        repeated = {k: dict(scores=dict.fromkeys(messages.ARMS, r["scores"]["assigned"]))
                    for k, r in rows.items()}
        output = messages.report(dict(rows=repeated, version=messages.LOCK))
        self.assertFalse(output["meets_screen"])
        self.assertTrue(output["tied_repeat"])
        self.assertEqual(output["effects"]["outlook"][0]["delta"], [0, 0, 0])

    def test_question_unit(self):
        low = dict(Micro=2, Macro=0, UPB=1, Judge=1)
        high = dict(Micro=3, Macro=1, UPB=0, Judge=0)
        pair = [dict(scores=dict(priority=high, repeat=low)),
                dict(scores=dict(priority=low, repeat=high))]
        result = taste.comparison([pair]*3, "repeat")
        for effect in result.values():
            self.assertEqual(effect["ci"], [0, 0])
        self.assertEqual(taste.comparison([[pair[0]]*2], "repeat")["Micro"]["ci"],
                         [33.3333, 33.3333])

    def test_shared_compatibility(self):
        one = dict(scores={"priority": dict(Macro=1), "blank": dict(Macro=0)},
                   other={"priority": dict(Macro=0), "blank": dict(Macro=1)})
        self.assertEqual(taste.common([one])["gains"], 0)
        one["other"]["priority"]["Macro"] = 1
        self.assertEqual(taste.common([one])["gains"], 1)


if __name__ == "__main__":
    unittest.main()
