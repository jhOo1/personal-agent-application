import json
import unittest

from recovery import prefixes


class PrefixTest(unittest.TestCase):
    def setUp(self):
        self.sources = [{"memory_id":"a","text":"first"},{"memory_id":"b","text":"second"}]

    def parse(self, rows, **more):
        proposal = {"influence":{"rankings":rows},**more}
        return prefixes(self.sources,["influence"],json.dumps(proposal))

    def test_only_reported_prefixes(self):
        rows = [{"memory_id":"b","order":"bc"},{"memory_id":"a","order":"A"}]
        self.assertEqual(self.parse(rows),{"b":"BC","a":"A"})
        rows[0]["order"] = "ABC"
        self.assertEqual(self.parse(rows),{"b":"ABC","a":"A"})

    def test_ambiguous_or_incomplete_identity_stays_invalid(self):
        row = {"memory_id":"a","order":"A"}
        for second in (row, {"memory_id":"x","order":"B"},{"memory_id":"b","order":"BB"},
                       {"memory_id":"b","order":"B>C"}, {"memory_id":"b","order":""},
                       {"memory_id":"b","order":"B","confidence":0.9}):
            self.assertIsNone(self.parse([row,second]))
        self.assertIsNone(self.parse([row]))
        self.assertIsNone(self.parse([row,{"memory_id":"b","order":"B"}],advice=""))
        raw = '{"influence":{"rankings":[{"memory_id":"a","order":"C","order":"A"},{"memory_id":"b","order":"B"}]}}'
        self.assertIsNone(prefixes(self.sources,["influence"],raw))


if __name__ == "__main__":
    unittest.main()
