"""Independently calculate corrected GEPA validation ranks from case-bound receipts."""

import argparse
from collections import Counter
from math import isclose
import json
from statistics import mean

import evolution_runner as core
from recover_partition_cache import OLD_PRIVATE, OLD_RUN, PRIVATE, RUN


def verify_cells(private, roots, mode, instruction):
    digest = core.sha(instruction)
    book = private / ("BASE" if instruction == core.SEED else mode) / "cells" / digest
    rows, missing = {}, []
    for uid, card in roots.items():
        path = book / f"{core.sha(uid)}.json"
        if not path.is_file():
            missing.append(uid)
            continue
        saved = core.READ(path)
        if saved["uid"] != uid:
            raise ValueError("case identity differs from its cell location")
        reparsed = core.measured(card, saved["responses"])
        if reparsed != saved["scores"]:
            raise ValueError("stored metric no longer matches the exact judge response")
        rows[uid] = saved
    return rows, missing


def calculate(private, roots, mode, pinned):
    engine = private / mode / "engine" / "candidates.json"
    candidates = pinned["candidates"] if pinned else core.READ(engine) if engine.is_file() else []
    summaries = []
    base, _ = verify_cells(private, roots, mode, core.SEED)
    for candidate in candidates:
        instruction = candidate["execution"]
        rows, missing = verify_cells(private, roots, mode, instruction)
        paired = Counter()
        for uid, row in rows.items():
            if uid not in base or any(value is None for scores in (row["scores"], base[uid]["scores"])
                                       for value in scores.values()):
                continue
            domain = roots[uid]["domain"]
            delta = core.metric(roots[uid], row["scores"]) - core.metric(roots[uid], base[uid]["scores"])
            label = "gain" if delta > 0 else "loss" if delta < 0 else "tie"
            paired[f"{domain}/{label}"] += 1
        objective = None if missing else mean(core.metric(roots[uid], row["scores"]) for uid, row in rows.items())
        summaries.append({"exact_cells": len(rows), "unsettled_cells": len(missing),
                          "missing_grade_cells": sum(any(v is None for v in row["scores"].values()) for row in rows.values()),
                          "recomputed_objective": objective, "paired_directions_vs_seed": dict(paired)})
    if pinned:
        expected = pinned["frontier_scores"]
        actual = [summary["recomputed_objective"] for summary in summaries]
        if (len(expected) != len(actual) or any(
                score is None or not isclose(ref, score, abs_tol=1e-12) for ref, score in zip(expected, actual))):
            raise ValueError(f"{mode} ranked validation scores cannot be reconstructed from actual roots")
        if pinned["best_index"] != max(range(len(expected)), key=expected.__getitem__):
            raise ValueError(f"{mode} winner does not match its recorded objective")
    return summaries


def physical_index(run, reference):
    digest = Counter()
    for path in run.glob("*/*/visible/*/record.json"):
        row = core.READ(path)
        if row["reference_config_sha256"] != reference:
            raise ValueError("physical journal service fingerprint unbound")
        if row["request_sha256"] != core.sha(core.READ(path.with_name("request.json"))):
            raise ValueError("physical journal request digest unbound")
        digest[row["request_sha256"]] += 1
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    plan = core.READ(OLD_PRIVATE / "FROZEN.json")
    registered = core.READ(PRIVATE / "CACHE_RECOVERY.json")
    if registered["original_plan_sha256"] != core.sha(plan):
        raise ValueError("legacy and corrected data pins are inconsistent")
    roots = {card["uid"]: card for card in plan["splits"]["frontier"]}
    report = {"frontier_roots": len(roots), "modes": {}}
    for mode in ("TRACE", "SCORE"):
        path = PRIVATE / mode / "GEPA_RESULT.json"
        pinned = core.READ(path) if path.is_file() else None
        if args.require_complete and pinned is None:
            raise ValueError(f"{mode} is not settled")
        report["modes"][mode] = {"terminal": pinned is not None,
                                 "candidates": calculate(PRIVATE, roots, mode, pinned)}
    before, after = (physical_index(run, plan["service"]) for run in (OLD_RUN, RUN))
    overlap = before.keys() & after.keys()
    report["physical_requests"] = {"legacy": sum(before.values()), "corrected": sum(after.values()),
                                   "legacy_signatures_dispatched_again": len(overlap)}
    if overlap:
        raise ValueError("a corrected physical request duplicates a legacy physical signature")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
