import json
import unittest
from run import policy
from qamc.complementary_records import candidates, complete


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.sources = [dict(memory_id="M", text="Must be nearby"), dict(memory_id="N", text="Often walks")]
        self.packet = policy.project({"query": "Choose"}, [dict(kind="choice", index=0, anchor="Choose"),
                                    dict(kind="independent", index=1, anchor="Choose")],
                                     [dict(d=0, id="M", quote="Must be nearby", kind="constraint")], {"M"})

    def test_closed_and_seen(self):
        self.assertFalse(candidates(self.packet, self.sources, False))
        self.assertEqual(candidates(self.packet, self.sources, True), self.sources[1:])
        self.assertFalse(candidates(dict(decisions=[]), self.sources, True))

    def test_provenance_and_scoping(self):
        row = dict(id="N", quote="Often walks", kind="situation", d=0, change="Propose a trail")
        raw = json.dumps([row, dict(row, kind="constraint"), dict(row, d=1), dict(row, change=""),
                          dict(row, quote="fabricated"), dict(row, id="unseen")])
        result = complete(self.packet, self.sources[1:], raw)
        self.assertEqual(len(result["decisions"][0]["evidence"]), 2)
        self.assertEqual(result["decisions"][1]["evidence"], [])
        self.assertNotIn("Propose", json.dumps(result))
        self.assertEqual(len(self.packet["decisions"][0]["evidence"]), 1)


if __name__ == "__main__":
    unittest.main()
