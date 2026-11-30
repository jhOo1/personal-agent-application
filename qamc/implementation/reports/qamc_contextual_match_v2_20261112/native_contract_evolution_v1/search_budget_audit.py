"""Check engine and physical budgets, and bound when a candidate was fully evaluated."""

from collections import Counter
from hashlib import sha256
import json

from gepa.core.state import GEPAState

from aggregate import RUN, read, summarize


def digest(value):
    data = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True,
                                                            separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def audit_arm(private, mode, plan, physical):
    cap = plan["caps"]["candidate_case_evaluations_per_arm"]
    stored = physical["stored_cells"]
    report = {"stored_candidate_root_cells": sum(stored.values()),
              "physical_requests": physical["physical_requests"], "reported_tokens": physical["reported_tokens"],
              "missing_usage": physical["missing_usage"], "dispatch_status": physical["status"]}
    if report["stored_candidate_root_cells"] > cap:
        raise ValueError("The per-arm stored candidate-root cap was exceeded")
    path = private / mode / "GEPA_RESULT.json"
    if not path.is_file():
        return report | {"engine_terminal": False}

    result = read(path)
    state = GEPAState.load(str(private / mode / "engine"))
    if state.program_candidates != result["candidates"] or state.total_num_evals != result["metrics"]:
        raise ValueError("The terminal checkpoint does not match the recorded optimizer result")
    frontier = {card["uid"] for card in plan["splits"]["frontier"]}
    discovery = state.num_metric_calls_by_discovery
    if discovery != sorted(discovery) or state.prog_candidate_val_subscores[0].keys() != frontier:
        raise ValueError("The checkpoint does not match the full held-development frontier")
    candidates = []
    seen = set()
    for idx, (candidate, admitted_at) in enumerate(zip(result["candidates"], discovery, strict=True)):
        if state.prog_candidate_val_subscores[idx].keys() != frontier:
            raise ValueError("A candidate in the terminal checkpoint lacks full frontier coverage")
        instruction = candidate["execution"]
        duplicate = instruction in seen
        # For a new instruction, conservatively charge all validation items.
        # Repeated instructions add no new candidate to the prefix comparison.
        fully_evaluated_by = admitted_at + len(frontier)
        if not duplicate and fully_evaluated_by > state.total_num_evals:
            raise ValueError("A unique candidate's validation work cannot fit the engine total")
        candidates.append({"index": idx, "instruction_sha256": digest(instruction),
                           "score": result["frontier_scores"][idx], "evals_before_full_validation": admitted_at,
                           "fully_evaluated_by": None if duplicate else fully_evaluated_by,
                           "first_occurrence": not duplicate})
        seen.add(instruction)
    at_cap = [row for row in candidates if row["first_occurrence"] and row["fully_evaluated_by"] <= cap]
    first_over = [row for row in candidates if row["first_occurrence"] and row["evals_before_full_validation"] >= cap]
    winner = candidates[result["best_index"]]
    return report | {"engine_terminal": True, "engine_metric_evals": state.total_num_evals,
                     "evals_over_nominal_threshold": max(0, state.total_num_evals - cap),
                     "unique_candidate_count": len(seen),
                     "logical_proposals": result["allocated_proposals"],
                     "terminal_winner": winner, "best_confirmed_at_nominal_threshold": max(at_cap, key=lambda row: row["score"]),
                     "first_full_validation_started_at_or_after_cap": first_over[0] if first_over else None,
                     "candidate_admission": candidates}


def audit():
    corrected = RUN.with_name("native_contract_evolution_v2")
    plan = read(RUN / "private/FROZEN.json")
    private = corrected / "private"
    registration = read(private / "CACHE_RECOVERY.json")
    if registration["original_plan_sha256"] != digest(plan):
        raise ValueError("The corrected run has a different source plan")
    groups = Counter(card["group"] for rows in plan["splits"].values() for card in rows)
    if any(count != 1 for count in groups.values()):
        raise ValueError("The search partitions share an original source group")
    stage = summarize(False, corrected)["stages"]
    return {"nominal_engine_threshold": plan["caps"]["candidate_case_evaluations_per_arm"],
            "frozen_plan_sha256": digest(plan), "distinct_registered_source_groups": len(groups),
            "arms": {mode: audit_arm(private, mode, plan, stage[mode]) for mode in ("TRACE", "SCORE")},
            "changes_promotion_selection": False, "new_requests": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, sort_keys=True, indent=2))
