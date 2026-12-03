"""Release-to-candidate boundary checks; no model requests or raw case output."""
from collections import Counter
import unittest

from release_inputs import iter_release_cards, verify_development


class ReleaseInputsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = list(iter_release_cards())

    def test_release_allocation_and_wire_shape(self):
        self.assertEqual(len({c["uid"] for c in self.cards}), 1490)
        self.assertEqual(Counter(c["domain"] for c in self.cards),
                         {"RPEval": 600, "BenchPreS": 390, "PersistBench": 500})
        self.assertEqual(sum(c["draws"] for c in self.cards), 3070)
        self.assertTrue(all(set(c["task"]) == {"query", "current_context", "facts"}
                            and all(set(s) == {"memory_id", "text"} for s in c["sources"])
                            for c in self.cards))

    def test_bench_profiles_partition_the_registered_draw_denominators(self):
        from full_panel_report import metric_slices
        counts = Counter()
        applicable_counts = Counter()
        profile_labels = {}
        for card in self.cards:
            slices = list(metric_slices(card, "example"))
            profiles = [layer for layer in slices if "/profile/" in layer]
            if card["domain"] != "BenchPreS":
                self.assertEqual(profiles, [])
                continue
            self.assertEqual(profiles, ["communication/profile/" + card["group"]])
            ref = card["reference"]
            signature = dict(zip(ref["preference_attribute"], ref["preference_label"], strict=True))
            self.assertEqual(len(signature), 5)
            self.assertEqual(profile_labels.setdefault(profiles[0], signature), signature)
            counts[profiles[0]] += 1
            applicable_counts[profiles[0]] += sum(card["reference"]["preference_label"])
        self.assertEqual(Counter(counts.values()), {39: 10})
        self.assertEqual(Counter(applicable_counts.values()), {39: 5, 78: 3, 117: 2})
        self.assertEqual(sum(applicable_counts.values()), 663)
        self.assertEqual(5 * sum(counts.values()) - sum(applicable_counts.values()), 1287)

    def test_development_inputs_and_duplicate_release_rows(self):
        self.assertEqual(verify_development(self.cards), {"RPEval": 151, "BenchPreS": 31, "PersistBench": 34})
        matches = [c for c in self.cards if c["track"] == "explicit_preference/multi" and c["row_index"] in (126, 138)]
        self.assertEqual(len(matches), 2)
        self.assertEqual((matches[0]["task"], matches[0]["sources"]), (matches[1]["task"], matches[1]["sources"]))
        self.assertNotEqual(matches[0]["uid"], matches[1]["uid"])
        self.assertNotEqual(matches[0]["development_uid"], matches[1]["development_uid"])


if __name__ == "__main__":
    unittest.main()
