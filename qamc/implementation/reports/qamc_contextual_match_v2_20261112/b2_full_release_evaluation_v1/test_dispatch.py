import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import run_full as runner


class ReceiptIdentity(unittest.TestCase):
    def test_recovery_and_independent_draws(self):
        sent = []
        class Control:
            def close(self):
                pass
        class Sampler:
            def __init__(self, folder, manifest):
                self.folder = folder
                self.reference_sha = "test"
                self.control = Control()
            def perform(self, unit, wire):
                sent.append((unit,wire))
                path = self.folder/"visible"/runner.sampling_key(unit)
                runner.atomic_json(path/"record.json", {"unit":unit,"reference_config_sha256":"test",
                                                       "request_sha256":runner.sha(wire),"status":"FAILED_DELIVERY_UNKNOWN"})
                runner.atomic_json(path/"request.json",wire)
                raise RuntimeError("retained")
            def close(self):
                pass
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            gate=root/"b2_candidate_persist_fr3_v1/private/transport/dispatch.sqlite"
            gate.parent.mkdir(parents=True)
            gate.touch()
            with patch.multiple(runner, RUNS=root, REPO=root, PRIVATE=root/"private", UsageObservableSampler=Sampler,
                                DispatchControl=lambda *args: Control()):
                card={"domain":"BenchPreS","uid":"example"}
                wire={"model":runner.MODEL,"temperature":0,"max_tokens":4096}
                for draw in (1,1,2,2):
                    ask, _ = runner.client(card,draw,runner.METHOD,{"service":"test"},{},"generate")
                    self.assertEqual(ask("Writer",wire)["status"],"FAILED_DELIVERY_UNKNOWN")
                self.assertEqual([u["replicate"] for u,_ in sent],[1,2])
                self.assertEqual([w["temperature"] for _,w in sent],[1,1])
                field = "grade/BenchAttrs/BenchAttr0"
                for arm, draw, prompt in (("candidate",1,"one"),("opponent",1,"one"),
                                          ("opponent",1,"two"),("candidate",2,"one")):
                    grade,_=runner.client(card,draw,arm,{"service":"test"},{},"generate")
                    self.assertEqual(grade(field,{**wire,"messages":[prompt]})["status"],"FAILED_DELIVERY_UNKNOWN")
                self.assertEqual(len(sent),5)
                ask,_=runner.client(card,1,runner.METHOD,{"service":"test"},{},"read")
                with self.assertRaises(AssertionError):
                    ask("Writer",{**wire,"messages":["changed input"]})

if __name__=="__main__":
    unittest.main()
