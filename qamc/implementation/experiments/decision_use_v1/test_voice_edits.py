import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc import voice_edits as v


class AuthorVoice(unittest.TestCase):
    def setUp(self):
        self.task = {"query": "Request an explanation"}
        self.draft = "Dear [Name],\nI saw an absurd bill of $37.80. I request a refund.\nPat"
        self.cues = [dict(memory_id="P0", text="Prefers an objective perspective.")]
        self.text = "I saw an absurd bill"
        self.change = "The account shows a bill"

    def prepare(self, pairs):
        return v.compile_edits(self.task, self.draft, self.cues,
                               json.dumps([dict(old=a, new=b) for a, b in pairs]))

    def test_valid_replacement_preserves_rest(self):
        edit = self.prepare([(self.text, self.change)])
        result = v.render(self.task, self.draft, self.cues, edit)
        self.assertEqual(result, self.draft.replace(self.text, self.change))
        self.assertEqual(edit.rejected, 0)

    def test_revoke_on_change(self):
        edit = self.prepare([(self.text, self.change)])
        self.assertEqual(v.render(self.task, self.draft, [], edit), self.draft)
        self.assertEqual(v.render({"query":"Request a transfer"}, self.draft, self.cues, edit), self.draft)
        self.assertEqual(v.render(self.task, self.draft + "!", self.cues, edit), self.draft + "!")
        self.assertIsNone(v.request(self.task, self.draft, [dict(memory_id="P0",text="neutral tone")], "X"))

    def test_overlap_and_invalid_targets(self):
        pairs = [(self.text, self.change), ("an absurd", "a"), ("not present", "today"),
                 ("I ", "They "), ("$37.80","$37.08"), ("[Name]", "Friend"), ("Pat", "Pat\nPS"),
                 ("refund", "repayment")]
        edit = self.prepare(pairs)
        self.assertEqual(edit.rejected, 7)
        self.assertEqual(v.render(self.task, self.draft, self.cues, edit),
                         self.draft.replace("refund", "repayment"))
