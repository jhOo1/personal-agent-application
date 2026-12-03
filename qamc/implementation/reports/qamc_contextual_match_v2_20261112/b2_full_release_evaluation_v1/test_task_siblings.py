from itertools import product
import unittest

from task_siblings import design, observed


class SiblingTest(unittest.TestCase):
    def test_task_only_ceiling_and_observed_writers(self):
        groups = {"same": [(True, (True, True)), (False, (False, False)), (True, None)],
                  "other": [(False, (True, False)), (False, (False, False))]}
        ceiling = max(sum(pred == y for pred, rows in zip(choices, groups.values()) for y, _ in rows)
                      for choices in product((False, True), repeat=len(groups)))
        self.assertEqual(design(groups)["best_hindsight_task_only_correct"], ceiling)
        found = observed(groups)
        self.assertEqual((found["writers"], found["writer_missing"]), (4, 1))
        self.assertEqual(found["hindsight_task_only_correct_on_observed_rows"], 3)
        self.assertEqual(found["exposure_matches_any_applicable"], 3)
        self.assertEqual(found["groups_with_at_least_one_correct_switch"], 1)


if __name__ == "__main__":
    unittest.main()
