"""Read-only settlement for existing native score receipts, even with missing cells."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import grade
import qualify as q


def observed(bundle):
    identity, jobs, *_ = bundle
    q.probe.OUT, q.probe.RUN = grade.PRIVATE, grade.RUN
    assert q.read(grade.PRIVATE / "FREEZE.json") == identity
    by_request = {}
    for key, wire in jobs.items():
        by_request.setdefault(q.sha(wire), []).append(key)
    responses = {}
    for path in grade.PRIVATE.glob("Grade*_MANIFEST.json"):
        stage = path.name.removesuffix("_MANIFEST.json")
        manifest = q.read(path)
        assert {u["unit"]["stage"] for u in manifest["units"]} == {stage}
        receipts = q.probe.stage_receipts(stage)
        for u in manifest["units"]:
            unit = u["unit"]
            key = unit["root_id"], unit["method"]
            digest = q.sha(u["request"])
            tag, field = unit["method"].rsplit("/",1)
            assert (unit["root_id"],tag,field) in by_request[digest]
            rec, answer = receipts[key]
            if rec:
                assert rec["request_sha256"] == digest
                assert rec["reference_config_sha256"] == identity["service_reference_sha256"]
                assert digest not in responses
                responses[digest] = dict(status=rec["status"],answer=answer,request_sha256=digest)
    for digest in by_request.keys()-responses.keys():
        responses[digest] = dict(status="UNISSUED",answer=None,request_sha256=digest)
    return [[*key,responses[digest]] for digest, keys in by_request.items() for key in keys]


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("asset",type=Path)
    arg = cli.parse_args()
    bundle = grade.prepare(arg.asset.read_bytes())
    rows = observed(bundle)
    # Reuse the original score parser without touching its running work area.
    with TemporaryDirectory() as scratch:
        private = Path(scratch)
        (private/"GRADES.json").write_text(json.dumps(rows))
        with patch.object(grade,"PRIVATE",private):
            data = grade.settle(bundle)
    print(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2))
