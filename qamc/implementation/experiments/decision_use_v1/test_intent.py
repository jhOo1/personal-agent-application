from copy import deepcopy
import json
import unittest

import intent_results as check


class IntentTest(unittest.TestCase):
    def setUp(self):
        self.meta = json.loads((check.HERE / "intent_meta.json").read_bytes())
        self.rows = []
        for label, (q, role, _) in self.meta.items():
            row = dict(label=label, question=q, role=role, action="NATIVE_EMPTY",
                       order="BCA" if role=="dominant" else "BAC",
                       groups=dict(v41=0, strict=int(role=="dominant"), first=1, plan=2, flat=3),
                       scores={a:dict.fromkeys(check.FIELDS, 0) for a in check.ORIGINAL})
            for a in ("first","strict"):
                if role == "dominant":
                    row["scores"][a].update(Macro=1,Micro=1)
            self.rows.append(row)
        self.ledger = dict(version=check.LOCK,digest=check.DIGEST, rows=self.rows)

    def test_complete_panel(self):
        stats = check.report(self.ledger, self.meta)
        self.assertEqual(stats["paired"]["v41"]["ci"], [33.33,33.33])
        self.assertTrue(stats["advance"])
        self.assertTrue(stats["structure"])
        self.assertEqual(stats["by_order"]["BCA"]["eligible_roles"], {"dominant":80})

    def test_reject_bad_group(self):
        bad = deepcopy(self.rows[0])
        bad["groups"]["strict"] = 2
        with self.assertRaises(ValueError):
            check.check_row(bad)

    def test_reject_rescore(self):
        bad = deepcopy(self.rows[0])
        bad["scores"]["strict"]["Judge"] = 1
        with self.assertRaises(ValueError):
            check.check_row(bad)

    def test_pairing(self):
        self.rows[0]["question"] += 1
        with self.assertRaises(ValueError):
            check.prepare(self.ledger,self.meta)

    def test_total_failure_kept(self):
        for r in self.rows:
            r["groups"] = dict.fromkeys(check.ORIGINAL,0)
            r["scores"] = {a:r["scores"]["v41"] for a in check.ORIGINAL}
            r["order"] = None
        stats = check.report(self.ledger,self.meta)
        self.assertFalse(stats["advance"])
        self.assertEqual(stats["by_order"]["BAC"]["summary"]["n"], 0)
        self.assertEqual(stats["all"]["n"], 240)
