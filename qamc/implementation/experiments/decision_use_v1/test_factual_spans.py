from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from qamc.factual_spans import removed, deliver


class FactualTerms(unittest.TestCase):
    def test_present_in_source_and_draft(self):
        task = dict(facts=["The event is at Hill House on 12 June.",
                           "His address is p@example.org.", "Budget is 2,300."])
        draft = "Hill House, June 12. Contact p@example.org. Cost 2300, reserve 4."
        edited = "hill house on 12 June. p@example.org. $2,300."
        self.assertEqual(removed(task, draft, edited), (0,0))
        self.assertEqual(deliver(task, draft, edited), edited)
        self.assertEqual(removed(task, draft, "Hill House, June 12."), (2,0))
        self.assertEqual(deliver(task, draft, "Hill House, June 12."), draft)

    def test_absent_draft_source(self):
        task = dict(facts=["One ticket costs 9.", "His address is City Hall."])
        self.assertEqual(removed(task, "Send to City Hall", "Send to the office"), (0,2))
        self.assertEqual(removed(task, "Please call soon", "Call"), (0,0))


if __name__ == "__main__":
    unittest.main()
