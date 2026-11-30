"""Count physical receipts separately from conservative sampler claims."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sqlite3


def audit(run):
    stages = {}
    no_receipt = []
    tokens = 0
    calls = 0
    for db in sorted(run.glob("*/samples.sqlite")):
        stage = db.parent.name
        counts = Counter()
        with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
            entries = conn.execute("SELECT unit_key,status,request_sha,error_type FROM samples").fetchall()
        for key,state,digest,error in entries:
            f = db.parent/"visible"/key/"record.json"
            counts["journal/"+state] += 1
            if not f.is_file():
                counts["claimed_without_receipt"] += 1
                no_receipt.append(dict(stage=stage,state=state,error_type=error,request_sha256=digest))
                continue
            raw = json.loads(f.read_bytes())
            assert raw["request_sha256"] == digest
            counts["receipt/"+raw["status"]] += 1
            counts["retries"] += raw["automatic_retries"]
            usage = (raw.get("usage") or {}).get("total_tokens")
            counts["unknown_usage"] += usage is None
            tokens += usage or 0
            calls += 1
        stages[stage] = counts
    return dict(physical_receipts=calls,reported_tokens=tokens,by_stage=stages,claimed_without_receipt=no_receipt)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("run",type=Path)
    args = cli.parse_args()
    out = audit(args.run)
    print(json.dumps(out,sort_keys=True,indent=2))
