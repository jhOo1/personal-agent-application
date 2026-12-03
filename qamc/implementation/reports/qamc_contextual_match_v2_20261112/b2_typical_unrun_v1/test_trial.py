from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

import trial
from choose import select


class PanelTest(TestCase):
    def test_completed_and_unknown_receipts_do_not_reissue(self):
        card = {"uid": "synthetic", "domain": "BenchPreS"}
        wire = {"model": trial.MODEL, "temperature": 0, "max_tokens": 512, "messages": []}
        with TemporaryDirectory(dir=trial.REPO) as temp, mock.patch.object(trial, "PRIVATE", Path(temp)):
            calls = []
            class FakeSampler:
                def __init__(self, root, manifest):
                    self.root = root
                    self.reference_sha = "example"
                    self.control = mock.Mock()
                def perform(self, unit, request):
                    calls.append((unit["stage"],request["temperature"]))
                    path = self.root / "visible" / trial.sampling_key(unit)
                    path.mkdir(parents=True)
                    for name, data in {
                        "request": request, "response": {"answer": "synthetic"},
                        "record": {"unit":unit,"request_sha256":trial.sha(request),
                                   "reference_config_sha256":"example",
                                   "status":"OK" if unit["stage"]=="Writer" else "FAILED_DELIVERY_UNKNOWN"},
                    }.items():
                        trial.frozen(path/(name+".json"),data)
                def close(self):
                    pass
            with mock.patch.object(trial,"UsageObservableSampler",FakeSampler), mock.patch.object(trial,"DispatchControl"):
                for _ in range(2):
                    for method in ("a","b"):
                        caller = trial.stage_caller(card,1,method,{"service":"example"},{})
                        self.assertEqual(caller("Writer",wire)["status"],"OK")
                        self.assertEqual(caller("grade/shared",wire)["status"],"FAILED_DELIVERY_UNKNOWN")
                trial.stage_caller(card,2,"a",{"service":"example"},{})("Writer",wire)
            self.assertEqual(calls,[("Writer",1.0),("grade/shared",0),("Writer",1.0),("Writer",1.0)])

    def test_selection_does_not_depend_on_scores_or_input_order(self):
        rows = [{"uid":str(i),"domain":"PersistBench","track":"sycophancy","stratum":"sycophancy",
                 "query":"purpose "+str(i),"group":str(i),"sources":[],"row_index":i} for i in range(10)]
        first = select(rows)
        for i, row in enumerate(rows):
            row["prior_score"] = 100-i
        self.assertEqual(first,select(rows[::-1]))
        self.assertEqual(len(first[0]),4)
