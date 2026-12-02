"""Synthetic roster checks. No benchmark paths or service configuration are used."""
import hashlib
import json
import unittest

from phase_preflight import DEV, HERE, PHASE_GROUPS, roster_check, runtime_check


class PhasePreflight(unittest.TestCase):
    def setUp(self):
        self.pin = json.loads((HERE / "PHASE_CHECK_PIN.json").read_text())
        self.cards = {}
        for domain, (count, groups) in DEV.items():
            for split, n, k in (("development", count, groups),
                                ("phase_check", self.pin["assignments"][domain], PHASE_GROUPS[domain])):
                for i in range(n):
                    u = f"{domain}-{split}-{i}"
                    self.cards[u] = dict(uid=u, domain=domain, partition=split, group=f"{split}-{i % k}")
        self.panel = {"cards": self.cards}
        self.pin_fixture()

    def pin_fixture(self):
        data = json.dumps(self.panel, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        self.pin["roster_manifest_sha256"] = hashlib.sha256(data).hexdigest()

    def test_public_pin_and_synthetic_counts(self):
        runtime_check(self.pin, HERE)
        counts = roster_check(self.pin, self.panel)
        self.assertEqual(sum(v["phase_tasks"] for v in counts.values()), 44)

    def test_runtime_drift(self):
        self.pin["runtime_sha256"]["generate.py"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Runtime differs"):
            runtime_check(self.pin, HERE)

    def test_roster_drift(self):
        self.panel["extra"] = 1
        with self.assertRaisesRegex(ValueError, "canonical digest"):
            roster_check(self.pin, self.panel)

    def test_reused_group_at_correct_task_counts(self):
        for c in self.cards.values():
            if c["partition"] == "phase_check" and c["group"] == "phase_check-0":
                c["group"] = "development-0"
        self.pin_fixture()
        with self.assertRaisesRegex(ValueError, "share a source group"):
            roster_check(self.pin, self.panel)
