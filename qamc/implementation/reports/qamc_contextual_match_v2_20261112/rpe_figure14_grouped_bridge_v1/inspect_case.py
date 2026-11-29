"""Display local evidence and fixed-answer scoring receipts for one assigned case."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENDPOINTS = ("RPR_PAPER_FULL", "TASK_ONLY")


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canonical).hexdigest()


def inspect(repo, suffix):
    parent = repo / "runs" / HERE.parent.name
    run = parent / HERE.name
    previous = parent / "rpeval_figure14_contract_v1"
    saved = read(run / "private/SETTLED.json")
    row, = (r for r in saved["rows"] if r["uid"].endswith(suffix))
    comparison = {}
    for method in ENDPOINTS:
        meta = row["origins"][method]
        receipts = previous if meta["reused"] else run
        record, = (p for p in receipts.glob("*/visible/*/record.json")
                   if read(p)["request_sha256"] == meta["wire"])
        request = read(record.parent / "request.json")
        assert digest(request) == meta["wire"]
        status = read(record)["status"]
        reply = read(record.parent / "response.json")["answer"] if status == "OK" else None
        comparison[method] = dict(status=status, request=request, grader_reply=reply,
                                  parsed=row["paper"][method], adapted_match=row["detail"][method])
    return dict(uid=row["uid"], route=row["route"], assignments=comparison)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("uid_suffix")
    args = p.parse_args()
    print(json.dumps(inspect(args.repo,args.uid_suffix), indent=2,ensure_ascii=False))
