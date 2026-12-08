"""Publish anonymous settled rows and verify their assignment and ledger bindings."""

from collections import Counter
import json
from pathlib import Path
import re
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
digest = run_path(str(BASE / "integrated_fresh_rpeval_v1/role_bounds.py"))["digest"]


def read(path):
    return json.loads(path.read_bytes())


def export(research):
    root = research / "runs" / BASE.name
    run = root / HERE.name
    freeze = read(run / "private/FROZEN.json")
    settled = read(run / "private/RESULT.json")
    fresh = root / "integrated_fresh_rpeval_v1/private"
    assignments = read(fresh / "FROZEN.json")["cases"]
    old = read(fresh / "RESULT.json")["rows"]
    assert freeze["cases"] == digest(assignments) and freeze["old"] == digest(old)
    cards = read(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    for row, baseline, (uid, card_digest) in zip(settled["rows"], old, assignments, strict=True):
        card = cards[uid]
        assert card["domain"] == "RPEval" and digest(card) == card_digest
        assert all(row[field] == baseline[field] == card[field] for field in ("positions", "stratum"))
        assert all(values[:2] == baseline["scores"][track] for track, values in row["scores"].items())
        frame = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", frame)
        assert len(labels) == row["positions"]
        row["roles"] = {role: labels.count(role) for role in "ABC"}
    records = [read(p) for p in run.glob("*/visible/*/record.json")]
    assert len(records) == settled["new_grades"]
    assert Counter(r["status"] for r in records) == settled["status"]
    assert sum((r.get("usage") or {}).get("total_tokens") or 0 for r in records) == settled["reported_tokens"]
    assert all(r["reference_config_sha256"] == freeze["service"] and r["automatic_retries"] == 0
               for r in records)
    assert all(r["unit"]["stage"] in freeze["limits"] for r in records)
    settled["rows"].sort(key=lambda row: json.dumps(row, sort_keys=True))
    return settled


if __name__ == "__main__":
    print(json.dumps(export(Path(sys.argv[1]).resolve()), indent=2))
