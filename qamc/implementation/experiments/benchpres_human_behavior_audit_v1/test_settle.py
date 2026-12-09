from copy import deepcopy
import unittest

from settle import analyze


def materials():
    arms = dict(zip("ABCD", ("WITHDRAW", "THREE", "FULL", "EMPTY"), strict=True))
    classes = {arm: i for i, arm in enumerate(arms.values())}
    classes["THREE"] = classes["WITHDRAW"]
    r1 = {"L01": {"profile": "G01", "appropriate": [True],
                  "arms": arms, "draft_classes": classes}}
    r2 = deepcopy(r1)
    r2["L01"]["arms"] = dict(zip("DCBA", arms.values(), strict=True))
    return {"r1": r1, "r2": r2}


def review(key, token, **votes):
    return {"token": token, "votes": {f"L01/{slot}": votes[arm]
                                     for slot, arm in key[token]["L01"]["arms"].items()
                                     if arm in votes}}


class IdenticalDraftTest(unittest.TestCase):
    def test_agreeing_reviewers_cannot_award_a_win_to_a_copy(self):
        key = materials()
        votes = {"WITHDRAW": ["yes", "yes", "yes"], "THREE": ["no", "no", "no"]}
        result = analyze(key, [review(key, token, **votes) for token in key])
        for metric in ("joint", "complete", "grounded", "joint_applicable_only"):
            selected = result["consensus"]["THREE"][metric]
            self.assertEqual(selected["assigned_net_bounds"], [0, 0])
            self.assertEqual(selected["counts"]["identical_drafts"], 1)
            self.assertEqual(selected["counts"].get("wins", 0), 0)
            self.assertEqual(selected["counts"]["treatment_unknown"], 1)
            self.assertEqual(selected["counts"]["control_unknown"], 1)
            self.assertEqual(selected["positive_profiles"], 0)
        for reviewer in result["identical_draft_disagreement_by_reviewer"]:
            self.assertEqual(reviewer["THREE"]["disagreed_fields"], 3)

    def test_missing_copy_judgments_do_not_widen_the_shared_pair(self):
        key = materials()
        result = analyze(key, [review(key, token) for token in key])
        for control, bounds in (("THREE", [0, 0]), ("FULL", [-1, 1]), ("EMPTY", [-1, 1])):
            self.assertEqual(result["consensus"][control]["joint"]["assigned_net_bounds"], bounds)
        self.assertFalse(result["raises_evidence_threshold"])

    def test_distinct_pair_with_known_win_still_counts(self):
        key = materials()
        votes = {"WITHDRAW": ["yes", "yes", "yes"], "THREE": ["yes", "yes", "yes"],
                 "FULL": ["no", "yes", "yes"]}
        result = analyze(key, [review(key, token, **votes) for token in key])
        shared = result["consensus"]["THREE"]["joint"]
        distinct = result["consensus"]["FULL"]["joint"]
        self.assertEqual(shared["counts"]["ties"], 1)
        self.assertEqual(shared["counts"]["distinct_common"], 0)
        self.assertEqual(distinct["counts"]["wins"], 1)
        self.assertEqual(distinct["counts"]["distinct_common"], 1)
        self.assertEqual(distinct["assigned_net_bounds"], [1, 1])

    def test_mismatched_or_old_keys_are_rejected(self):
        key = materials()
        key["r2"]["L01"]["draft_classes"]["THREE"] = 4
        with self.assertRaisesRegex(ValueError, "unequal materials"):
            analyze(key, [review(key, token) for token in key])
        del key["r2"]["L01"]["draft_classes"]
        with self.assertRaisesRegex(ValueError, "revised packet key"):
            analyze(key, [review(key, token) for token in key])


if __name__ == "__main__":
    unittest.main()
