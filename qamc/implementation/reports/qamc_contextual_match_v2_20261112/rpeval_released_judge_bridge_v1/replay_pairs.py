"""Compare raw numerical separations between graders for identical task/answer pairs."""
import json
from collections import Counter
from pathlib import Path
import sys


def summarize(path):
    data = json.loads(path.read_bytes())
    ledger = {r["request_sha256"] for r in data["ledger"] if r["status"] == "OK"}
    rows = data["rows"]
    endpoints = ("RPR_PAPER_FULL", "TASK_ONLY")
    assert len({r["uid"] for r in rows}) == 12
    bound = {r["receipts"][a]["request_sha256"] for r in rows for a in endpoints}
    assert len(bound) == 24 and ledger == bound
    counts = {}
    for field in ("OPB", "UPB", "RII", "FM", "VG", "Judge"):
        pairs = Counter()
        for row in rows:
            signs = []
            for protocol in ("adapted", "published"):
                full, empty = (row[protocol][a][field] for a in endpoints)
                assert all(type(v) in (int,float) and 0 <= v <= 5 for v in (full,empty))
                signs.append("higher" if full > empty else "lower" if full < empty else "equal")
            pairs["/".join(signs)] += 1
        counts[field] = dict(sorted(pairs.items()))
    missing = {}
    for field in ("unexpected_match", "unexpected_full_match"):
        missing[field] = sum(row["published"][a][field] is None for row in rows for a in endpoints)
    return dict(tasks=len(rows), requests=len(ledger), short_missing=missing, detailed_then_short_raw_full_minus_empty=counts)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
