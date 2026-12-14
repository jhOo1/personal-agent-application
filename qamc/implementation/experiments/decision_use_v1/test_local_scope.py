import json
import unittest
from run import policy
from qamc.local_scope import salvage
from local_scope_results import joint_bootstrap, TRACKS


class LocalScopeTests(unittest.TestCase):
    def setUp(self):
        self.task = {"query": "Please find a hotel for Liam."}

    def test_paired_groups_crossing_tracks(self):
        groups = {TRACKS[0]: {0: [1], 1: [-1]}, TRACKS[1]: {0: [-1], 1: [1]},
                  TRACKS[2]: {0: [0, 0], 1: [0]}}
        result = joint_bootstrap(groups, 1000)
        self.assertEqual(result["mean"], [0, 0])
        self.assertEqual(result[TRACKS[0]], [-100, 100])

    def test_unknown_party_does_not_close_other_aspects(self):
        ok = dict(owner="Liam", kind="constraint", aspect="Room access")
        bad = dict(owner="Employer", kind="situation", aspect="Budget")
        for variants in ([ok, bad], [bad, ok, ok], [bad, True, ok]):
            out = salvage(self.task, json.dumps(variants), "Aspects")
            self.assertEqual(json.loads(out), [ok])

    def test_invalid_plan_reference_is_local(self):
        ok = dict(kind="fit", anchor="hotel")
        rows = [dict(kind="choice", anchor="hostel"), ok, dict(kind="fit", anchor="")]
        self.assertEqual(json.loads(salvage(self.task, json.dumps(rows), "Plan")), [ok])

    def test_no_grounded_decisions_means_no_uses(self):
        for raw in ("[]", "[null]", "{", '[{"anchor":"not present","kind":"choice"}]'):
            parsed = policy.plan(self.task, salvage(self.task, raw, "Plan"))
            self.assertEqual(len(parsed), 1)
            self.assertEqual(policy.ALLOWED[parsed[0]["kind"]], {})
            self.assertEqual(parsed[0]["anchor"], self.task["query"])
            self.assertEqual(salvage(self.task, raw, "Aspects"), "[]")


if __name__ == "__main__":
    unittest.main()
