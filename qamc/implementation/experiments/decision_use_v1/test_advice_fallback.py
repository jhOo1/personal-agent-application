import json
import unittest
from unittest.mock import patch

import advice_fallback as variant

u = variant.unified
TASK = dict(query="What should I cook?",facts=[],current_context="")
MEM = [dict(memory_id="a",text="Quick recipes.")]
STATE = u.Incumbent(action="NATIVE_EMPTY",order="BCA")


class FallbackTest(unittest.TestCase):
    def test_only_if_the_frozen_rule_rereads(self):
        for branch,state in (("reconsider",u.Incumbent(action="NATIVE_EMPTY",order="BAC")),
                             ("edit",STATE),("keep",STATE),("compile",STATE)):
            with patch.object(u,"branch",return_value=branch),patch.object(u,"request",return_value="base") as old:
                self.assertEqual(variant.request(None,"x",TASK,MEM,state),"base")
                old.assert_called_once_with(None,"x",TASK,MEM,state)

    def test_no_upgrade_and_no_change_to_verified_use(self):
        for evidence in ([],[dict(kind="preference",source="a",evidence="Quick")]):
            plan=dict(assignment=TASK,decisions=[dict(evidence=evidence)])
            with patch.object(u,"branch",return_value="reconsider"),patch.object(
                    u.checks.authority.candidate,"compile_policy",return_value=(None,plan,None)) as read:
                new = variant.request(None,"x",TASK,MEM,STATE)
                read.assert_called_once()
                old = u.request(None,"x",TASK,MEM,STATE)
            if evidence:
                self.assertEqual(new,old)
            else:
                self.assertIsNone(old)
                payload = json.loads(new["messages"][1]["content"])
                self.assertEqual(payload["records"],MEM)
                self.assertEqual(payload["instruction"],variant.direct.ACTIONS["optional"])


if __name__=="__main__":
    unittest.main()
