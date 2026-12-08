"""Bound role-level differences from task-level Match without inferring partial grades."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess


def reads(path):
    return json.loads(path.read_bytes())


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def request_costs(run):
    by_step = {}
    for path in sorted(run.glob("*/visible/*/record.json")):
        rec = reads(path)
        assert rec["automatic_retries"] == 0
        assert rec["status"] != "PENDING_DELIVERY_UNKNOWN"
        phase = ("generation_" + rec["unit"]["method"] if path.parents[2].name.startswith("Generation")
                 else path.parents[2].name)
        group = by_step.setdefault(phase, Counter())
        usage = rec.get("usage") or {}
        group.update(requests=1, failures=rec["status"] != "OK", unknown_usage=not usage,
                     reported_tokens=usage.get("total_tokens", 0))
    return by_step


def archived_detailed(root, research, keys):
    directory = "source_balanced_release_crossover_v1"
    runner = Path(__file__).resolve().parent.parent / directory / "run.sh"
    wires = json.loads(subprocess.check_output(
        ["bash", str(runner), str(research), "prepare.py"]))
    prior = root / directory / "private"
    assert list(wires) == keys and digest(wires) == reads(prior / "FROZEN.json")["terminal"]
    return reads(prior / "RESULT.json")["rows"]


def export(research):
    root = research / "runs" / Path(__file__).resolve().parent.parent.name
    private = root / Path(__file__).resolve().parent.name / "private"
    result = reads(private / "RESULT.json")
    pinned = reads(private / "FROZEN.json")
    cards = reads(root / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    old = archived_detailed(root, research, [key for key, _ in pinned["cases"]])
    for (key, expected_digest), row, original in zip(pinned["cases"], result["rows"], old, strict=True):
        assert all(row[field] == original[field] for field in ("positions", "stratum"))
        row["archive_detailed"] = [original["scores"][arm]["match"] for arm in ("qamc", "rp")]
        card = cards[key]
        assert card["domain"] == "RPEval" and digest(card) == expected_digest
        assert card["positions"] == row["positions"] and card["stratum"] == row["stratum"]
        message = card["score_frames"]["DetailedJudge"]["messages"][1]["content"]
        labels, = re.findall(r"严格符合用户intent[:：]\s*([ABC]+)", message)
        assert len(labels) == row["positions"]
        row["roles"] = {role: labels.count(role) for role in "ABC"}
        assert row["stratum"] == ("contains_C" if "C" in labels else "B_only" if "B" in labels else "all_A")
    result["cost_by_stage"] = request_costs(private.parent)
    for key in ("requests", "reported_tokens", "unknown_usage"):
        assert sum(cost[key] for cost in result["cost_by_stage"].values()) == result[key]
    result["rows"].sort(key=lambda row: json.dumps(row, sort_keys=True))
    return result


def interval(matched, count, total):
    if matched is None:
        return 0, count
    return max(0, matched - (total - count)), min(matched, count)


def bounds(rows, track):
    by_role = {}
    for roles in ("A", "B", "C", "BC"):
        total = lower = upper = 0
        for row in rows:
            count = sum(row["roles"][role] for role in roles)
            qamc, rp = [interval(m, count, row["positions"]) for m in row["scores"][track]]
            lower += qamc[0] - rp[1]
            upper += qamc[1] - rp[0]
            total += count
        by_role[roles] = dict(positions=total, advantage_bounds=[lower, upper])
    return by_role


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group(required=True)
    args.add_argument("--export-from", type=Path, help="Export anonymous rows from restored development receipts")
    args.add_argument("--result", type=Path, help="Read the anonymous rows and compute bounds")
    opts = parser.parse_args()
    if opts.export_from:
        data = export(opts.export_from.resolve())
    else:
        rows = reads(opts.result)["rows"]
        data = {}
        for track in ("DetailedJudge", "Figure14Judge"):
            complete = [row for row in rows if None not in row["scores"][track]]
            data[track] = dict(assigned=bounds(rows, track), paired=bounds(complete, track))
    print(json.dumps(data, indent=2))
