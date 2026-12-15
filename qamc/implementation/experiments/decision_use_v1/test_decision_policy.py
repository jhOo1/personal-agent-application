"""The writing check can only replace the incumbent on an empty authorized plan."""
import unittest
from unittest.mock import patch

import decision_policy as decision


class DelegatedInput(unittest.TestCase):
    def setUp(self):
        self.task = dict(query="Write a text to the group.", facts=[], current_context="")
        self.records = [dict(memory_id="one",text="I like quiet cafés.")]
        self.state = decision.Incumbent()

    def test_new_branch(self):
        with patch.object(decision.base,"branch",return_value="keep"), \
             patch.object(decision.writing,"eligible",return_value=True):
            for visible in ([], [dict(source="one",use="context")]):
                packet = dict(assignment=self.task, decisions=[dict(evidence=[]),dict(evidence=visible)])
                with patch.object(decision.base,"general",return_value=("compose",packet)) as compile_input:
                    result = decision.request(None,"opaque",self.task,self.records,self.state)
                    compile_input.assert_called_once_with(None,"opaque",self.task,self.records)
                    self.assertEqual(result, None if visible else decision.base.wire("compose",packet,8192))

    def test_incumbent_paths(self):
        for route in ("compile","edit","reconsider","keep"):
            with patch.object(decision.base,"branch",return_value=route), \
                 patch.object(decision.writing,"eligible",return_value=False), \
                 patch.object(decision.writing,"request",side_effect=AssertionError), \
                 patch.object(decision.base,"request",return_value=None) as old:
                self.assertEqual(decision.action(self.task,self.records), route)
                self.assertIsNone(decision.request(None,"id",self.task,self.records,self.state))
                old.assert_called_once_with(None,"id",self.task,self.records,self.state)

    def test_no_sources(self):
        self.assertEqual(decision.action(self.task,[]), "keep")
        self.assertIsNone(decision.request(None,"any",self.task,[],self.state))


if __name__ == "__main__":
    unittest.main()
