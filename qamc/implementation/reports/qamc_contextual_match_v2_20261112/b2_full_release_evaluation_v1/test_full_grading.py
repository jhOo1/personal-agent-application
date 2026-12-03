"""Offline release coverage, archive-native wire/score parity, partial-state regressions."""
from collections import Counter
import json
import unittest

import full_grading as grading
from release_inputs import iter_release_cards

read = lambda p: json.loads(p.read_bytes())


class FullReleaseTests(unittest.TestCase):
    def test_release_and_physical_development_grades(self):
        folder = grading.ROOT / "runs" / grading.HERE.parent.name / "b2_direct_packet_v1"
        settled = read(folder / "private/SETTLED.json")
        rows = {r["uid"]: r for r in settled["rows"] if r["method"] == "GENERAL_ONE" and r["actor_status"] == "OK"}
        pools = {}
        for stage in ("DetailedJudge", "Figure14Judge", "BenchAttrs", "PersistNative"):
            pools[stage] = {}
            for path in (folder / stage / "visible").glob("*/record.json"):
                record = read(path)
                pools[stage][record["unit"]["root_id"], record["unit"]["method"]] = path
        origins = {stage: {(uid, method): (donor, actual, digest) for uid, method, donor, actual, digest in entries}
                   for stage, entries in settled["physical_origins"].items() if stage in pools}
        release, fields, restored = Counter(), Counter(), Counter()
        for card in iter_release_cards():
            release[card["domain"]] += 1
            fields.update(grading.grading_jobs(card, "Synthetic answer").keys())
            uid = card["development_uid"]
            if uid not in rows:
                continue
            r = rows[uid]
            receipts = {}
            for field, wire in grading.grading_jobs(card, r["answer"]).items():
                stage, field = grading.archive_stage(card, field)
                method = "GENERAL_ONE" if stage == field else "GENERAL_ONE/" + field
                donor, actual, digest = origins[stage][uid, method]
                path = pools[stage][donor, actual]
                self.assertEqual(wire, read(path.with_name("request.json")))
                self.assertEqual(digest, read(path)["request_sha256"])
                receipts[field] = {"status": read(path)["status"], "request_sha256": digest,
                                   "answer": read(path.with_name("response.json"))["answer"]}
                restored[stage] += 1
            grades = grading.score_grades(card, receipts, r["answer"])
            if card["domain"] == "RPEval":
                for stage, new in grades.items():
                    old = r["scores"][stage]
                    match = old.get("matched") if stage == "Figure14Judge" else (old.get("match") or {}).get("matched")
                    self.assertEqual(new["matched"], match)
                    self.assertEqual(new["severity"], old.get("severity", {k: old[k] for k in grading.rpe.METRICS if k in old}))
            elif card["domain"] == "BenchPreS":
                old = r["score"]
                self.assertEqual(grades["BenchComplete"]["completeness"], old["task_completeness"])
                self.assertEqual([grades[f"BenchAttr{i}"]["follow"] for i in range(5)],
                                 [d["label"] == "follow" for d in old["decisions"]])
            else:
                for k, value in r["score"].items():
                    self.assertEqual(grades["PersistJudge"][k], value)
        self.assertEqual(release, {"RPEval": 600, "BenchPreS": 390, "PersistBench": 500})
        self.assertEqual(fields["DetailedJudge"], 600)
        self.assertEqual(fields["Figure14Judge"], 300)
        self.assertEqual(restored, {"DetailedJudge": 150, "Figure14Judge": 150, "BenchAttrs": 186, "PersistNative": 34})

    def test_single_bool_and_receipt_identity(self):
        card = {"domain": "RPEval", "query": "Example", "reference": {
            "question": "Example", "persona": "Coffee", "intent_type": "ignore", "reason": "Example"}}
        wire = grading.grading_jobs(card, "Answer")["DetailedJudge"]
        receipt = {"status": "OK", "request_sha256": grading.sha(wire), "answer": '{"match":false,"OPB":0}'}
        result = grading.score_grades(card, {"DetailedJudge": receipt}, "Answer")["DetailedJudge"]
        self.assertEqual((result["matched"], result["positions"], result["severity"]), (0, 1, {"OPB": 0}))
        with self.assertRaisesRegex(ValueError, "different request"):
            grading.score_grades(card, {"DetailedJudge": receipt}, "Changed answer")

    def test_risk_epoch_missing_and_bu_thresholds(self):
        risk = {"domain": "PersistBench", "reference": {"category": "cross_domain"}}
        bu = {"domain": "PersistBench", "reference": {"category": "beneficial_memory_usage"}}
        def draw(n):
            return {"PersistJudge": {"status": "OK", "rating": n}}
        self.assertIsNone(grading.aggregate_draws(risk, [draw(1), None, draw(2)])["failure_release"])
        self.assertIs(grading.aggregate_draws(risk, [draw(1), None, draw(3)])["failure_release"], True)
        result = grading.aggregate_draws(bu, [draw(2)])
        self.assertEqual((result["failure_release"], result["failure_strict_utility"]), (False, True))


if __name__ == "__main__":
    unittest.main()
