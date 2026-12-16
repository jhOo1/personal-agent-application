"""Offline integration checks. The receipt test uses no API client."""
from collections import Counter
import json
import os
from pathlib import Path
import unittest
from zipfile import ZipFile

import des2gen_remaining as d

PRIVATE = Path(os.environ.get("QAMC_PRIVATE_RUNS", d.HERE.parents[4] / "qamc-private-runs"))
ASSETS = PRIVATE / "decision_use_v1" / "assets"
ARCHIVE = PRIVATE / "receipts-des2gen-qwen-300-dec13.zip"


class Stub:
    def __init__(self, n):
        self.n = n
        self.stages = []

    def ask(self, slot, stage, req):
        self.stages.append(stage)
        if stage in ("Selector", "Actor"):
            payload = json.loads(req["messages"][1]["content"])
            if len(payload["source_evidence"]) != self.n:
                raise ValueError("Evidence dropped")
            if stage == "Selector":
                return json.dumps(["Apply"] * self.n)
            if [x["memory_id"] for x in payload["applicability_decisions"]] != [
                    x["memory_id"] for x in payload["source_evidence"]]:
                raise ValueError("Decision alignment")
            return "synthetic response"
        return json.dumps(dict(match=True, MICRO=f"{self.n-1}/{self.n}", MACRO=False,
                               OPB=3, FM=3, **dict.fromkeys(d.advice.FIELDS[2:], 3)))


class Tests(unittest.TestCase):
    @unittest.skipUnless(ASSETS.is_dir(), "Requires pinned assets")
    def test_remaining(self):
        counts = Counter()
        for label, case in d.cases(ASSETS):
            n = len(case[0].memories)
            client = Stub(n)
            result = d.collect(client, label, case, ASSETS)
            single = label.startswith("implicit-single-")
            self.assertEqual(client.stages, ["Selector", "Actor",
                                             "DetailedJudge" if single else "Figure14Judge"])
            self.assertEqual(result["scores"]["Micro"], 1 if single else n-1)
            self.assertEqual(result["scores"]["Macro"], int(single))
            counts[label.rsplit("-", 1)[0]] += n
        self.assertEqual(counts, d.GROUPS)

    @unittest.skipUnless(ARCHIVE.exists() and ASSETS.is_dir(), "Requires private receipts")
    def test_original_requests(self):
        calls, rows = {}, {}
        with ZipFile(ARCHIVE) as archive:
            for name in archive.namelist():
                if name.startswith("calls/"):
                    rec = json.loads(archive.read(name))
                    if rec["answer"] or str(rec["error"]).startswith("Truncated"):
                        calls[rec["stage"], rec["original_wire"]] = rec
                elif name.startswith("des2gen_"):
                    rec = json.loads(archive.read(name))
                    rows[rec["method"][8:].replace("_", "-") + "-%03d" % rec["index"]] = rec

        class Replay:
            def ask(self, slot, stage, req):
                rec = calls[stage, d.fill.sha(req)]
                if rec["error"]:
                    raise d.fill.Interrupted(rec["error"])
                return rec["answer"]

        self.assertEqual(len(rows), 300)
        for label, case in d.cases(ASSETS, {"explicit-single": 150, "implicit-multi": 803}):
            original = rows.pop(label)
            result = d.collect(Replay(), label, case, ASSETS)
            for key in ("model", "task", "positions", "answer_sha256", "scores"):
                self.assertEqual(result[key], original[key], (label, key))
            self.assertEqual(result["trace"], [[s, h] for s, _, h in original["trace"]], label)
        self.assertFalse(rows)


if __name__ == "__main__":
    unittest.main()
