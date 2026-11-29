"""Recompute qualification and summary arithmetic from public, safe numeric records."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    results = json.loads((HERE / "RESULTS.json").read_bytes())
    rows, pairs = results["rows"], results["pairs"]
    assert len(rows) == 18 and len(pairs) == 6 and len({r["uid"] for r in rows}) == 6
    assert len({r["request_sha256"] for r in rows}) == 18
    by_case = {(r["uid"], r["path"]): r for r in rows}
    assert len(by_case) == len(rows)
    for p in pairs:
        a, b = [by_case[p["uid"], name] for name in ("default", "xhigh")]
        lo, hi = a["reasoning"], b["reasoning"]
        valid = a["complete"] and b["complete"] and lo is not None and hi is not None
        assert p["valid"] == valid
        assert p["gain"] == (hi-lo if valid else None)
        assert p["qualifies"] == bool(valid and hi-lo >= max(256, 0.25*lo))
    assert results["status"] == Counter(r["status"] for r in rows)
    receipts = [r for r in rows if r["status"] != "UNISSUED"]
    assert sum(r["total"] or 0 for r in receipts) == results["tokens"]
    assert results["actual"] == len(receipts)
    assert results["retries"] == sum(r["retries"] for r in receipts)
    assert sum(r["total"] is None for r in receipts) == results["partial_usage"]

    eligible = [p for p in pairs if p["qualifies"]]
    viable = [p for p in pairs if p["valid"]]
    assert results["qualified_effort"] == (
        len(eligible) >= 4 and len({p["benchmark"] for p in eligible}) >= 2
        and len(viable) >= 5 and len({p["benchmark"] for p in viable}) == 3)
    max_ok = [r for r in receipts if r["path"] == "max" and r["complete"] and "qwen3.8-max" in r["returned_models"]]
    assert results["qualified_max"] == (len(max_ok) >= 5 and len({r["benchmark"] for r in max_ok}) == 3)
    print("Verified allocations, observed usage and frozen gateway qualification rules.")


if __name__ == "__main__":
    main()
