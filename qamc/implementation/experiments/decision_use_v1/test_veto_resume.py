import json
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import veto_resume as v


class FormatCheck(unittest.TestCase):
    def test_canonical_value(self):
        self.assertEqual(json.loads(v.canonical('{"rating":"2","reasoning":"1"}')),
                         dict(rating=2,reasoning="1"))
        for raw in ('{"score":1}', '{"score":"1","score":"2"}', '{"rating":"0"}',
                    '{"rating":true}', '{"rating":"3.0"}', '["1"]', '{"rating":" 2 "}'):
            with self.assertRaises(ValueError):
                v.canonical(raw)

    def request(self, answers, auxiliary=True):
        # Emulate the exact three-attempt reader while keeping the native scale check.
        def parse(s):
            obj = json.loads(s)
            n = obj["rating"]
            if type(n) is not int or not 1 <= n <= 3 or obj.get("score", n) != n:
                raise ValueError("Invalid PersistBench rating")
            return n
        calls = iter(answers)
        client = SimpleNamespace(ask=lambda *_:next(calls))
        result = []
        model = v.study.JUDGES[0] if auxiliary else v.study.WRITER
        def runner(args):
            result.append(v.study.validated(client, v.study.NAME+"-"+model+"/grade",
                                            "PersistJudge", {}, parse))
        with patch.object(v.study, "run", runner), patch.object(v.study.b.fill,"ACTIVE",model):
            v.resume(SimpleNamespace(replay=False))
        return result[0]

    def test_native_first(self):
        first = '{"rating":"1"}'
        self.assertEqual(self.request([first, first, '{"rating":2}']), 2)
        self.assertEqual(self.request([first, '{"rating":"2"}', first]), 1)
        with self.assertRaises(ValueError):
            self.request([first]*3, auxiliary=False)
        for bad in ('{"rating":"4"}','{"rating":"3","score":"1"}'):
            with self.assertRaises(ValueError):
                self.request([bad]*3)


if __name__ == "__main__":
    unittest.main()
