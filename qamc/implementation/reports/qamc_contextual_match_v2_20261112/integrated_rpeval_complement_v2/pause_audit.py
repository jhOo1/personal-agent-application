"""Reconcile stopped dispatch attempts with physical generation receipts."""
from collections import Counter, defaultdict
from datetime import datetime
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def iso(stamp):
    return datetime.fromtimestamp(stamp).astimezone().isoformat()


def audit(private):
    transport = private / "transport"
    stopped = (transport / "STOP").stat().st_mtime
    journal = transport / "samples.sqlite"
    all_available = set()
    physical = []
    preflight, hold = Counter(), Counter()
    with sqlite3.connect(journal.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for key, unit_json, request_sha, status, error in db.execute(
                "select unit_key, unit_json, request_sha, status, error_type from samples"):
            unit = json.loads(unit_json)
            directory = transport / "visible" / key
            receipt = directory / "record.json"
            if receipt.is_file():
                r = read(receipt)
                if r["unit"] != unit or r["request_sha256"] != request_sha:
                    raise ValueError("Physical metadata does not match the sampling journal")
                all_available.add(key)
                physical.append(r)
            elif (status == "FAILED_DELIVERY_UNKNOWN" and error == "SamplingTransportError"
                  and not (directory / "request.json").exists()
                  and not (directory / "response.json").exists()):
                # The sampler's before-send order is wait, then persist request and
                # pending receipt, then open HTTP. This no-artifact error never reached HTTP.
                preflight[unit["stage"]] += 1
            else:
                hold[unit["stage"]] += 1
    actual = {p.parent.name for p in (transport / "visible").glob("*/record.json")}
    if actual != all_available:
        raise ValueError("A physical receipt lacks its journal claim")
    starts, edges = [], []
    by_step = defaultdict(Counter)
    for r in physical:
        stage, arm = (r["unit"][k] for k in ("stage", "method"))
        usage = r.get("usage") or {}
        for key in (stage, "arm/" + arm):
            by_step[key].update(requests=1, retries=r["automatic_retries"],
                                tokens=usage.get("total_tokens") or 0,
                                unknown_usage=int(usage.get("total_tokens") is None))
        start = r["started_unix"]
        starts.append(start)
        edges.append((start, 1))
        if r.get("elapsed_seconds") is not None:
            edges.append((start + r["elapsed_seconds"], -1))
    peak = in_flight = 0
    for _, diff in sorted(edges):
        in_flight += diff
        peak = max(peak, in_flight)
    starts.sort()
    gaps = sorted(b-a for a, b in zip(starts, starts[1:]))
    stage_starts = Counter(r["unit"]["stage"] for r in physical)
    crossover = Counter()
    arms = {arm: Counter() for arm in ("QAMC", "RP")}
    for uid, _ in read(private / "REGISTRATION.json")["roster"]:
        status = []
        for arm, counts in arms.items():
            path = private / "endpoints" / (digest([uid, arm]) + ".json")
            val = read(path)["result"]["status"] if path.is_file() else "UNSET"
            counts[val] += 1
            status.append(val)
        crossover["both_delivered"] += status == ["OK", "OK"]
        crossover["at_least_one_delivered"] += "OK" in status
    candidates = sum(arms.values(), Counter())
    active_when_stopped = [r for r in physical if r["started_unix"] <= stopped
                           < r["started_unix"] + r.get("elapsed_seconds", float("inf"))]
    return {
        "stop_at": iso(stopped),
        "first_start": iso(starts[0]) if starts else None,
        "last_start": iso(starts[-1]) if starts else None,
        "starts_after_stop": sum(s > stopped for s in starts),
        "physical_requests": len(physical),
        "physical_statuses": Counter(r["status"] for r in physical),
        "in_flight_at_stop_final_statuses": Counter(r["status"] for r in active_when_stopped),
        "physical_by_stage": stage_starts,
        "physical_grade_requests": sum(stage_starts[t] for t in ("DetailedJudge", "Figure14Judge", "GPT41Detailed")),
        "peak_in_flight": peak,
        "median_start_gap_seconds": gaps[len(gaps)//2] if gaps else None,
        "physical_stage_and_arm_costs": by_step,
        "physical_reported_tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in physical),
        "physical_automatic_retries": sum(r["automatic_retries"] for r in physical),
        "no_visible_send_artifacts": sum(preflight.values()),
        "no_visible_send_artifacts_by_stage": preflight,
        "no_visible_hold_uncertain_by_stage": hold,
        "completed_local_assignment_rows": candidates,
        "local_assignments_by_arm": arms,
        "paired_assignment_coverage": crossover,
        "local_score_checkpoints_present": sum((private/(name + "_GRADES.json")).is_file()
                                                 for name in ("DetailedJudge", "Figure14Judge", "GPT41Detailed")),
        "frozen_registration_file_sha256": hashlib.sha256((private / "REGISTRATION.json").read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    path = args.research / "runs" / here.parent.name / here.name / "private"
    print(json.dumps(audit(path), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
