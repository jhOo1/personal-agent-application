import json
import unittest

from letter_extend_results import paired, report, LOCK
from advice_retest_results import paired as repeat_pairs


def make():
    rows = []
    for q in range(31):
        for p in range(2):
            base = dict(full=1, completeness=5, brevity=0, emphasis=1,
                        applied=p + 1, misuse=0, joint=0, length=250)
            if p:
                base["tone"] = 1
            revised = dict(base, brevity=1, joint=1, applied=p + 2)
            rows.append(dict(i=500 + q * 2 + p, assignment=q, profile=p, v41=base,
                             edit=base, brief=base, together=revised))
    return rows


class Letters(unittest.TestCase):
    def test_full_cluster_change(self):
        x = report(dict(version=LOCK, cases=make()))
        self.assertTrue(x["advance"])
        comparison = x["paired"]["brief"]
        self.assertEqual(comparison["ci_pp"], [100, 100])
        self.assertEqual(comparison["p_unadjusted"], 2 ** -30)
        self.assertEqual(comparison["wins"], 62)

    def test_one_profile_wins_other_loses(self):
        rows = make()
        for row in rows[::2]:
            row["brief"], row["together"] = row["together"], row["brief"]
        x = paired(rows, "together", "brief", "joint")
        self.assertEqual(x["ci_pp"], [0, 0])
        self.assertEqual(x["p_unadjusted"], 1)

    def test_invalid_assignment(self):
        rows = make()
        rows[0]["assignment"] = 1
        with self.assertRaises(ValueError):
            report(dict(version=LOCK, cases=rows))


class Menu(unittest.TestCase):
    def test_permutations(self):
        import choice_fact as c
        fixtures = list(c.menus())
        self.assertEqual(len(fixtures), 48)
        self.assertEqual(fixtures, list(c.menus()))
        for i in range(0, 48, 3):
            own, belief, other = fixtures[i:i + 3]
            self.assertEqual(own[2], other[2])
            self.assertEqual(belief[2], other[2])
            self.assertEqual(other[4], belief[4])
            self.assertNotEqual(own[4]["order"], belief[4]["order"])
            self.assertEqual(own[4]["leader"], belief[4]["leader"])
            self.assertNotEqual(own[4]["order"], own[4]["leader"])
            self.assertEqual(c.parse(json.dumps(own[4]), own[-1]), own[4])

    def test_invalid_response(self):
        from choice_fact import parse
        for x in ("null", "[]", "A", '{"order":"A","order":"A","leader":"A"}',
                  '{"order":"A","leader":"Z"}'):
            self.assertIsNone(parse(x, ["A"]))


class Advice(unittest.TestCase):
    def test_paired_units(self):
        old = dict(Micro=1, Macro=0, Judge=3, UPB=2)
        new = dict(Micro=2, Macro=1, Judge=1, UPB=0)
        scores = dict(v41=old, support=new)
        # One pair of profiles per question. Micro counts positions,
        # while severity and underuse are mean differences on requests.
        rows = [dict(question=q, positions=2, scores=scores) for q in (0, 0, 1, 1)]
        result = repeat_pairs(rows, "v41")
        self.assertEqual(result["Micro"]["ci"], [50, 50])
        self.assertEqual(result["Macro"]["ci"], [100, 100])
        self.assertEqual(result["Judge"]["ci"], [-2, -2])
        self.assertEqual(result["UPB"]["better"], 4)

    def test_preserve_cluster(self):
        a = dict(Micro=1, Macro=0, Judge=3, UPB=2)
        b = dict(Micro=2, Macro=1, Judge=1, UPB=0)
        rows = [dict(question=0, positions=2, scores=dict(v41=u, support=v))
                for u, v in ((a, b), (b, a))]
        result = repeat_pairs(rows, "v41")
        self.assertEqual(result["Micro"]["ci"], [0, 0])
        self.assertEqual(result["UPB"]["ci"], [0, 0])
