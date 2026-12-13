"""Synthetic completions of the public gaps. No additional answer file is read."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

if __package__:
    from . import contrast
else:
    import contrast


def synthetic(choices=(0, 1, 3, 1)):
    frozen = json.loads(contrast.INPUTS.read_bytes())
    return [dict(price=d["price"], mode=d["mode"], rows=d["rows"], request=d["request"], choice=y)
            for d, y in zip(frozen, choices, strict=True)]


class ContrastTests(unittest.TestCase):
    def test_one_answer_per_shared_input(self):
        extra = synthetic()
        saved = deepcopy(extra)
        r = contrast.report(extra)
        self.assertEqual(extra, saved)
        self.assertEqual(r["requests"], dict(original=92, added=4, added_assignments=7, invalid_added=0))
        self.assertEqual(r["totals"], dict(unique=[32, 32], tied=[16, 32]))
        self.assertEqual(r["pairs"], dict(unique=[16, 16], tied=[0, 16]))
        self.assertEqual(r["both_prices"], [0, 16])
        self.assertEqual(r["interaction"], 16)
        self.assertEqual([r["groups"][g]["totals"]["tied"] for g in ("switch", "stable")],
                         [[9, 16], [7, 16]])
        for g, expected in (("switch", "changed"), ("stable", "stayed")):
            group = r["groups"][g]
            self.assertEqual(group["n"], 16)
            self.assertEqual(group["price_change"]["plus_secondary"][expected], 16)
            self.assertEqual(group["price_change"]["plus_secondary"]["both_correct"], 16)
        # Equivalent orderings have no effect.
        extra[0]["rows"].reverse()
        self.assertEqual(contrast.report(extra[::-1]), r)

    def test_opposite_answers_change_groups_without_changing_total(self):
        r = contrast.report(synthetic((3, 2, 0, 1)))
        self.assertEqual(r["totals"]["tied"], [16, 32])
        for g in ("switch", "stable"):
            self.assertEqual(r["groups"][g]["adding_secondary"]["tied"]["gains"], 8)

    def test_invalid_is_wrong_and_never_a_valid_change(self):
        r = contrast.report(synthetic([None] * 4))
        self.assertEqual(r["totals"], dict(unique=[32, 31], tied=[13, 32]))
        self.assertEqual(r["interaction"], 20)
        self.assertEqual(r["requests"]["invalid_added"], 4)
        self.assertEqual(r["adding_secondary"]["tied"]["invalid"], 6)
        self.assertEqual(r["adding_secondary"]["unique"]["losses"], 1)
        self.assertEqual(r["price_change"]["required"]["invalid"], 6)
        self.assertEqual(r["groups"]["stable"]["price_change"]["plus_secondary"]["stayed"], 15)
        self.assertEqual(r["both_prices"], [0, 15])

    def test_real_choices_and_plan_reuse(self):
        r = contrast.report(synthetic())
        for arm, expected in {"compiled": (14, 14, 13), "full": (15, 16, 15), "prior": (12, 10, 6),
                              "records": (14, 15, 14), "broad": (16, 16, 16)}.items():
            a = r["arms"][arm]
            actual = [a["price_change"][g]["both_correct"] for g in ("switch", "stable")]
            self.assertEqual((*actual, a["both_prices"]), expected)
        album = r["album"]
        self.assertFalse(album["same_plan"])
        self.assertEqual((album["item"], album["side"]), (10, 1))
        self.assertEqual((album["role_by_id"]["M0"], album["role_by_id"]["M3"]), ("secondary", "required"))
        self.assertEqual(album["unique"]["choices"]["full"], "C")
        self.assertEqual(album["unique"]["choices"]["compiled"], "D")
        self.assertIn(["records", "broad", "plus_secondary"], album["unique"]["same_request"])
        self.assertIn(["compiled", "full", "records"], album["tied"]["same_request"])
        self.assertEqual(album["tied"]["choices"]["prior"], "D")
        self.assertEqual(album["tied"]["winner"], "C")

    def test_reject_overwrites_split_or_duplicate_receipts(self):
        sample = synthetic()
        bad = [sample[:3], sample + [sample[0]], [sample[0], *sample[:3]],
               [dict(sample[0], rows=[18]), dict(sample[0], rows=[19]), *sample[1:]]]
        for changes in [dict(rows=[0, 1]), dict(rows=[18, 18]), dict(rows=[18., 19]),
                        dict(price="unique"), dict(mode=1), dict(mode=False),
                        dict(request=sample[1]["request"]), dict(request="a" * 64),
                        dict(request=sample[0]["request"].upper()), dict(choice=True), dict(choice=4)]:
            bad.append([dict(sample[0], **changes), *sample[1:]])
        missing = deepcopy(sample)
        del missing[0]["choice"]
        bad.append(missing)
        for case in bad:
            with self.subTest(case=case[0]["rows"]), self.assertRaises(ValueError):
                contrast.report(case)

    def test_reject_altered_registration(self):
        with patch.object(contrast, "REGISTERED", "0" * 64), self.assertRaisesRegex(ValueError, "registration"):
            contrast.report(synthetic())


if __name__ == "__main__":
    unittest.main()
