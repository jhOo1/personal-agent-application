"""Check one unchanged benchmark request through the existing project API."""
import argparse
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
SWEEP = run_path(str(HERE.parent / "rpeval_three_grader_sweep_v1/trial.py"))
MODEL = "claude-3.7-sonnet"


def probe(research, execute):
    root = research / "runs" / HERE.parent.name
    previous = root / "rpeval_kimik2_half_panel_v1/private"
    read = SWEEP["READ"]
    first = read(previous / "Exact_manifest.json")["units"][0]
    uid, arm = (first["unit"][name] for name in ("root_id", "method"))
    wire = dict(first["request"], model=MODEL)
    jobs = [(uid, arm, wire)]
    cards, *_ = SWEEP["PAIRED"]["reconstruct"](research)
    os.umask(0o077)
    directory = root / HERE.name / "private"
    directory.mkdir(parents=True, exist_ok=True)
    service = read(previous / "PLAN.json")["service"]
    with SWEEP["TRIAL"]["lock"](directory / "runner.lock"):
        receipts, ledger = SWEEP["stage_requests"](root, directory, "Exact", MODEL, service, jobs, execute)
        receipt = receipts[uid, arm]
        scores = SWEEP["TRIAL"]["validated"](receipt["doc"], SWEEP["FIGURE"], cards[uid]["positions"])
        records = [read(p) for p in (directory / "Exact/visible").glob("*/record.json")]
        return {"model": MODEL, "ledger": ledger, "status": receipt["status"],
                "valid_fields": [field for field, value in scores.items() if value is not None],
                "receipts": [{k: r.get(k) for k in ("http_status", "returned_models", "finish_reason", "error")} for r in records]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("action", choices=("run", "replay"))
    args = parser.parse_args()
    print(json.dumps(probe(args.research.resolve(), args.action == "run"), indent=2))
