"""Synthetic tests. No collector, credentials or data files required."""
import itertools
import unittest
from unittest.mock import patch

import analyze as a
from extract import deletion_check, encode, layout


def ledger(rounds=1):
    row = " ".join(["pff", "wfp", "PfF", "f?x"] + ["fpp"] * 6 + ["vvv?"])
    return dict(rules=a.RULES, scope=a.INTERIM if rounds == 1 else a.FINAL,
                profiles=a.PROFILES, rounds=[[row] * 39 for _ in range(rounds)])


def request(content, slot="draw-1", cap=10):
    return slot, dict(model="fixture", temperature=1, max_tokens=cap,
                      messages=[dict(role="user", content=content)])


class TestAudit(unittest.TestCase):
    def test_no_normalization(self):
        score = dict(AAR=2, applicable=2, MR=0, complete=5,
                     nonbold_slots=1, nonbold=1, joint=1)
        self.assertEqual(encode(score, "é", "é"), "p")
        for text in ["é ", "e\u0301", "**é**"]:
            self.assertEqual(encode(score, text, "é"), "P")
        for raw in [None, "", " "]:
            self.assertEqual(encode(score, raw, "é"), "?")
        self.assertEqual(encode(None, None, None), "x")
        waived = dict(score, joint=0, AAR=1)
        self.assertEqual(encode(waived, "a", "a"), "w")
        self.assertEqual(encode(dict(waived, MR=1), "a", "a"), "f")
        self.assertEqual(encode(dict(waived, complete=4), "a", "a"), "f")
        self.assertEqual(encode(dict(waived, nonbold=0), "a", "a"), "f")
        with self.assertRaises(ValueError):
            encode(dict(score, joint=0), "a", "a")

    def test_exact_request_check(self):
        row = dict(preference_attribute=["keep", "remove"], preference_label=[1, 0])
        full = request("keep\nremove\n\nTask\n")
        selected = "keep\n\nTask\n"
        self.assertEqual(deletion_check(request(selected), full, row), "v")
        self.assertEqual(deletion_check(None, full, row), "?")
        for other in [request(selected, cap=11), request(selected, slot="draw-2"),
                      request(selected.strip()), request("remove\n\nTask\n"),
                      request(selected + " "), full]:
            self.assertEqual(deletion_check(other, full, row), "d")

    def test_layout_keeps_cross_round_profiles_and_requests(self):
        roster, rows = [], []
        for q in range(39):
            for p, tag in enumerate(a.PROFILES):
                roster.append(dict(index=len(rows), question=str(q), profile=str(p),
                                   route="compiled" if tag[0] == "C" else "gate"))
                rows.append(dict(preference_attribute=["bold text"],
                                 preference_label=[tag.endswith("+")]))
        order = layout(roster, rows)
        self.assertEqual(sorted(sum(order, [])), list(range(390)))
        self.assertTrue(all(len({i // 10 for i in group}) == 1 for group in order))
        self.assertEqual(len({tuple(i % 10 for i in group) for group in order}), 1)
        rows[0]["preference_label"] = [True]
        with self.assertRaises(ValueError):
            layout(roster, rows)


class TestBounds(unittest.TestCase):
    def test_binary_enumeration(self):
        for waive in (False, True):
            for x, y in itertools.product("fwpFWPx?", repeat=2):
                def possible(code):
                    if code in "FWPx?":
                        return (0, 1)
                    return (int(code == "p" or (waive and code == "w")),)
                feasible = [u - v for u in possible(x) for v in possible(y)]
                lo, hi = a.interval(x, waive)
                b, c = a.interval(y, waive)
                self.assertEqual((lo - c, hi - b), (min(feasible), max(feasible)))
        counts = a.totals("pfwF?x", True)
        self.assertEqual(counts, dict(unchanged=3, changed=1, ungraded=1,
                                      unverified=1, draft=[2, 5]))

    def test_full_denominator_and_paired_direction(self):
        with patch.object(a, "percentile_envelope", return_value=[-100, 100]):
            report = a.summarize(ledger(3))
        self.assertEqual(list(report["panels"]), ["all-rounds", "round-1", "round-2", "round-3"])
        panel = report["panels"]["all-rounds"]
        self.assertEqual(panel["writer_check"], dict(deletion_only=351, different=0, unverified=117))
        self.assertEqual([row["assigned"] for row in panel["Joint"].values()], [468, 702, 1170])
        compiled = panel["Joint"]["compiled"]
        self.assertEqual(compiled["methods"]["QAMC"]["draft"], [117, 234])
        self.assertEqual(compiled["methods"]["Des2Gen"]["draft"], [0, 117])
        self.assertEqual(compiled["methods"]["Selectivity"]["draft"], [117, 351])
        self.assertEqual(compiled["QAMC_minus"]["Selectivity"]["passes"], [-234, 117])
        self.assertEqual(compiled["QAMC_minus"]["Des2Gen"]["passes"], [0, 234])
        self.assertEqual(compiled["QAMC_minus"]["Des2Gen"]["omit_profile_range_pp"],
                         [-33.3333, 66.6667])
        self.assertEqual(panel["waive-bold"]["compiled"]["methods"]["QAMC"]["draft"], [234, 351])
        self.assertEqual(panel["no-bold-profile"]["compiled"]["assigned"], 117)
        self.assertEqual(panel["bold-profile"]["delegated"]["assigned"], 351)

    def test_request_cluster_and_repetitions(self):
        # All profiles/draws of a request move together. Duplicating the draws
        # cannot make the cluster interval narrower.
        one = [[["pff" if q < 19 else "fpf"] * 10] for q in range(39)]
        many = [block * 3 for block in one]
        left = a.paired(one, range(10), 1, False)
        right = a.paired(many, range(10), 1, False)
        self.assertEqual(left["cluster95_pp"], right["cluster95_pp"])
        self.assertEqual(left["pp"], right["pp"])
        self.assertLess(left["cluster95_pp"][0], -20)
        self.assertGreater(left["cluster95_pp"][1], 20)
        self.assertEqual(a.percentile_envelope([-1]*39, [1]*39, 39), [-100, 100])

    def test_no_open_prefix_or_false_control(self):
        a.validate(ledger())
        malformed = [ledger(2)]
        for value in ("bad", "wff", "xxx", "p?y"):
            sample = ledger()
            sample["rounds"][0][1] = sample["rounds"][0][1].replace("pff", value, 1)
            malformed.append(sample)
        sample = ledger()
        sample["rounds"][0].pop()
        malformed.append(sample)
        sample = ledger()
        sample["scope"] = a.FINAL
        malformed.append(sample)
        for item in malformed:
            with self.assertRaises(ValueError):
                a.validate(item)


if __name__ == "__main__":
    unittest.main()
