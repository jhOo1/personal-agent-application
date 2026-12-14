import copy
import unittest
from run import policy
from qamc import situational_use as action


class BackgroundTests(unittest.TestCase):
    def test_background_only(self):
        record = dict(kind="situation", source="M1", evidence="I work from home", use="supply context")
        rule = dict(kind="constraint", source="M3", evidence="Budget cap $50", use="require")
        untouched = dict(kind="independent", evidence=[])
        packet = dict(assignment={"query": "Suggest a lamp"},
                      decisions=[dict(kind="choice", evidence=[record, rule]), untouched])
        initial = copy.deepcopy(packet)
        repeat = action.writer(packet, "repeat")
        self.assertEqual(repeat, (policy.WRITE, initial))
        new_instruction, changed = action.writer(packet, "use")
        self.assertNotEqual(new_instruction, policy.WRITE)
        self.assertEqual(changed["decisions"][0]["evidence"], [dict(record, use="background for this decision only"), rule])
        self.assertEqual(changed["decisions"][1], untouched)
        self.assertEqual(changed["assignment"], packet["assignment"])
        omitted = action.writer(packet, "omit")[1]
        self.assertEqual(omitted["decisions"][0]["evidence"], [rule])
        self.assertEqual(action.writer(omitted, "use"), (policy.WRITE, omitted))
        self.assertEqual(packet, initial)


if __name__ == "__main__":
    unittest.main()
