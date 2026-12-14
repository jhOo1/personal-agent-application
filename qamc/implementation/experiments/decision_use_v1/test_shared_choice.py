import unittest
from shared_choice import ARMS, fixtures, summarize, choose_count


class SharedChoiceTests(unittest.TestCase):
    def test_exact_best_and_shared(self):
        panels = {k: (t, p) for k, t, p in fixtures()}
        self.assertEqual(len(panels), 16)
        cases = []
        for key, (t, profiles) in panels.items():
            self.assertEqual(len(set.intersection(*(set(p["feasible"]) for p in profiles))), 1)
            self.assertIn("Kai", t["query"])
            for profile in profiles:
                self.assertTrue(profile["sources"][int(profile["holder"][-1])]["text"].startswith("Kai"))
            absent = next(x for x in ("Elm", "Bay", "Sky", "Ash")
                          if all(x not in p["feasible"] for p in profiles))
            predictions = [dict(outputs=dict(dict.fromkeys(ARMS, absent), checked=p["optimum"]))
                           for p in profiles]
            cases.append(dict(key=key, layout=key.split("-")[1], profiles=predictions))
        result = summarize(cases, panels)
        self.assertEqual(result["shared"]["checked"]["recovered_shared"], 16)
        self.assertEqual(result["different"]["checked"]["recovered_shared"], 0)
        self.assertEqual(result["different"]["checked"]["both_correct"], 8)
        self.assertEqual(result["different"]["task"]["correct"], 0)
        self.assertEqual(result["different"]["task"]["same_valid_choice"], 8)

    def test_count_keeps_type(self):
        def packet(evidence):
            return dict(decisions=[dict(index=0, evidence=evidence)])
        p, q, r = (dict(source=x, kind=k) for x, k in zip("abc", ("view", "constraint", "constraint")))
        chosen, size = choose_count(packet([p, q, r]), packet([r]))
        self.assertIn(chosen, [packet([q]), packet([r])])
        self.assertEqual(size, 2)
        self.assertEqual(choose_count(packet([p, q, r]), packet([])), (packet([]), 1))


if __name__ == "__main__":
    unittest.main()
