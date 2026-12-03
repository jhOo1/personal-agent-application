from unittest import TestCase

from full_panel_report import Comparison, source_sensitivity


class SourceSensitivityTest(TestCase):
    def test_unequal_group_sizes_and_incomplete_pairs(self):
        draw = Comparison()
        draw.add([2, 0], "a", denominator=3)
        draw.add([0, 1], "b")
        draw.add([1, None], "c")
        self.assertEqual(draw.result()["omit_one_source"], {
            "observed_groups": 2, "estimable_omissions": 2,
            "min_delta": -1, "max_delta": 2 / 3})

    def test_same_profile_removed_from_every_draw(self):
        draws = [Comparison() for _ in range(3)]
        for i, draw in enumerate(draws):
            draw.add([i == 0, i != 0], "a")
            draw.add([i != 0, i == 0], "b")
        result = source_sensitivity(draws)
        self.assertEqual((result["min_delta"], result["max_delta"]), (-1 / 3, 1 / 3))

    def test_omission_leaving_an_empty_draw_is_unknown(self):
        first, second = Comparison(), Comparison()
        first.add([1, 0], "a")
        second.add([0, 1], "b")
        result = source_sensitivity([first, second])
        self.assertEqual(result["estimable_omissions"], 0)
        self.assertIsNone(result["min_delta"])
        self.assertIsNone(result["max_delta"])
