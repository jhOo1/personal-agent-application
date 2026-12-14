import json
import unittest
from unittest.mock import patch

import unified as u
import unified_results as review


TASK = dict(query="Which model would you choose?", facts=[], current_context="")
HISTORY = [dict(memory_id="one",text="I prefer light laptops.")]


class Unified(unittest.TestCase):
    def test_empty_profile_never_calls_reader(self):
        self.assertIsNone(u.request(None,"key",TASK,[],u.Incumbent(),check="local"))

    def test_specialist_preserves_access_and_weak_second_choice(self):
        with patch.object(u,"branch",return_value="reconsider"):
            for state in (u.Incumbent(action="KEEP",order="BCA"),
                          u.Incumbent(action="NATIVE_EMPTY",order="BAC")):
                self.assertIsNone(u.request(None,"key",TASK,HISTORY,state))
            with patch.object(u.checks.authority.candidate,"compile_policy",
                              return_value=(None,dict(decisions=[]),None)) as reader:
                state = u.Incumbent(action="NATIVE_EMPTY",order="BCA")
                self.assertIsNone(u.request(None,"key",TASK,HISTORY,state))
                reader.assert_called_once_with(None,"key",TASK,HISTORY)

    def test_public_prompt_only_when_the_packet_is_empty(self):
        # The eligibility decision depends on visible evidence, never a previous score.
        for evidence in ([],[dict(source="one",use="rank")]):
            packet = dict(assignment=TASK,decisions=[dict(evidence=evidence)])
            with patch.object(u,"branch",return_value="compile"), \
                 patch.object(u,"general",return_value=("write",packet)), \
                 patch.object(u.checks,"assess",return_value=dict(link=None)) as reader:
                result = u.request(None,"key",TASK,HISTORY,u.Incumbent(),check="local")
                self.assertEqual(result,u.wire("write",packet,8192))
                self.assertEqual(reader.call_count,int(not evidence))

    def test_delivery_uses_only_linked_preferences(self):
        cues = [dict(memory_id="a",text="The author prefers concise responses."),
                dict(memory_id="b",text="The author prefers a courteous tone."),*HISTORY]
        req = u.message(TASK,cues,"Draft")
        records = json.loads(req["messages"][1]["content"])["author_style"]
        self.assertEqual([r["source"] for r in records],["a","b"])
        self.assertIsNone(u.message(TASK,cues[1:],"Draft"))
        standpoint = [dict(memory_id="c",text="I prefer a neutral perspective.")]
        self.assertIsNone(u.message(TASK,standpoint,"Draft"))
        with self.assertRaises(ValueError):
            u.message(TASK,cues+standpoint,"Draft","general")

    def test_cannot_substitute_an_unmatched_retest(self):
        with self.assertRaises(ValueError):
            review.validate(dict(version=review.LOCK,rows={}),{"missing"})
