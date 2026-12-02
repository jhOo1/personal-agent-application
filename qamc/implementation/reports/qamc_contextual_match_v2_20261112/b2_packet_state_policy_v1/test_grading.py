"""Regression checks for grading receipt identity and failure reuse."""
import unittest
from qamc.common import sha
from score_deliveries import shared_grader


class FirstDraw(unittest.TestCase):
    def test_scope_and_failed_draws(self):
        calls = []

        def dispatch(uid, method, stage, field, wire):
            calls.append((uid, method, stage, field))
            return {"status": "FAILED_DELIVERY_UNKNOWN", "answer": None, "request_sha256": sha(wire)}

        grade = shared_grader(dispatch)
        wire = {"model": "qwen3.8-flash", "messages": []}
        first = grade("a", "parent", "BenchAttrs", "attr0", wire)
        self.assertIs(grade("a", "candidate", "BenchAttrs", "attr0", wire), first)
        grade("a", "candidate", "BenchAttrs", "attr1", wire)
        grade("b", "candidate", "BenchAttrs", "attr0", wire)
        grade("a", "candidate", "BenchAttrs", "attr0", {**wire, "temperature": 0})
        self.assertEqual(len(calls), 4)

    def test_wrong_hash_is_rejected(self):
        grade = shared_grader(lambda *args: {"request_sha256": "wrong", "status": "OK", "answer": "3"})
        with self.assertRaisesRegex(ValueError, "unbound"):
            grade("a", "candidate", "PersistNative", "PersistJudge", {})


if __name__ == "__main__":
    unittest.main()
