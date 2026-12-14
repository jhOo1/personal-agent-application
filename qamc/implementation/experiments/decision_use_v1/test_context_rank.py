import unittest
import paired_jobs
from qamc.context_rank import project, evidence


class Sources(unittest.TestCase):
    def setUp(self):
        self.tastes = {"kind":"choice", "evidence":[dict(source="A", kind="preference"),
                                                    dict(source="B", kind="preference")]}
        self.event = {"kind":"personal", "evidence":[dict(source="C", kind="situation")]}
        self.view = dict(decisions=[self.tastes, self.event])

    def test_withdraw_authority(self):
        self.assertEqual(project(self.view, False), self.view)
        withdrawn = dict(decisions=[self.tastes])
        self.assertEqual(project(withdrawn, False)["decisions"][0]["evidence"], [])
        self.assertEqual(project(withdrawn, True), withdrawn)

    def test_cannot_authorize_itself(self):
        self.event["evidence"][0]["source"] = "A"
        self.assertEqual(evidence(self.view)["independent"], set())
        self.assertEqual(project(self.view, False, "personal"), self.view)
        self.assertNotEqual(project(self.view, False), self.view)

    def test_incidental_background(self):
        self.event["kind"] = "fit"
        self.assertTrue(evidence(self.view)["anywhere"])
        self.assertFalse(evidence(self.view)["personal"])
        self.assertEqual(project(self.view, False, "anywhere"), self.view)
        self.assertNotEqual(project(self.view, False), self.view)
