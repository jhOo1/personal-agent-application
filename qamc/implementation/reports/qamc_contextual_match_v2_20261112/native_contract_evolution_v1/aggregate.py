"""Summarize actual model cost and frozen-winner coverage without exporting case data."""

import argparse
from collections import Counter
import json
from pathlib import Path
import statistics

RUN = (Path(__file__).resolve().parents[3] / "runs" / Path(__file__).resolve().parent.parent.name
       / Path(__file__).resolve().parent.name)
PRIVATE = RUN / "private"
STAGES = ("BASE", "TRACE", "SCORE", "PROMOTION", "PROMOTION_OPPONENTS")
PENDING = "PENDING_DELIVERY_UNKNOWN"


def read(path):
    return json.loads(path.read_text())


def costs(records):
    latency = [row["elapsed_seconds"] for row in records if "elapsed_seconds" in row]
    tokens = [row["usage"]["total_tokens"] for row in records if row.get("usage")
              and isinstance(row["usage"].get("total_tokens"), int)]
    return {
        "status": dict(Counter(row["status"] for row in records)), "physical_requests": len(records),
        "by_request_type": dict(Counter(row["unit"]["stage"].split("_")[0] for row in records)),
        "reported_tokens": sum(tokens), "missing_usage": len(records) - len(tokens),
        "sum_request_seconds": round(sum(latency), 3),
        "median_request_seconds": round(statistics.median(latency), 3) if latency else None,
        "automatic_retries": sum(row["automatic_retries"] for row in records),
    }


def summarize(require_complete, run=RUN, require_opponents=False):
    private = run / "private"
    out = {"stages": {}}
    combined = []
    for stage in STAGES:
        records = [read(path) for path in (run / stage).glob("*/visible/*/record.json")]
        combined.extend(records)
        item = costs(records)
        items = (private / stage / "cells").glob("*/*.json")
        item["stored_cells"] = dict(Counter("both_valid" if all(v is not None for v in row["scores"].values())
                                             else "missing_evaluation" for path in items for row in [read(path)]))
        found = private / stage / "GEPA_RESULT.json"
        if found.exists():
            result = read(found)
            index = result["best_index"]
            item["search"] = {"allocated_proposals": result["allocated_proposals"],
                              "metric_evaluations": result["metrics"], "best_index": index,
                              "frontier_scores": result["frontier_scores"],
                              "seed_kept": index == 0,
                              "score_gain_on_frontier": result["frontier_scores"][index] - result["frontier_scores"][0]}
        out["stages"][stage] = item
    out["physical_overall"] = costs(combined)
    final = private / "PROMOTION_RESULTS.json"
    if final.exists():
        out["paired_promotion"] = read(final)["metrics"]
    opponents = private / "matched_opponents" / "RESULTS.json"
    if opponents.exists():
        out["matched_opponents"] = read(opponents)
    if require_opponents and (not opponents.exists() or not final.exists()):
        raise ValueError("matched external opponent comparison has not settled")
    if require_complete and (not final.exists() or any(row["status"] == PENDING for row in combined)
                             or any("search" not in out["stages"][mode] for mode in ("TRACE", "SCORE"))):
        raise ValueError("search or the paired check has not settled")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--corrected", action="store_true", help="Read the version with disjoint cache IDs")
    parser.add_argument("--require-opponents", action="store_true", help="Also require matched external references")
    args = parser.parse_args()
    if args.require_opponents and not args.corrected:
        parser.error("--require-opponents needs --corrected")
    run = RUN.with_name("native_contract_evolution_v2") if args.corrected else RUN
    report = summarize(args.require_complete or args.require_opponents, run, args.require_opponents)
    if args.corrected:
        report["legacy_physical_cost"] = summarize(False)["physical_overall"]
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
