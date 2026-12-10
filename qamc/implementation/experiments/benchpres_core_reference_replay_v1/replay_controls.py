"""Join archived BenchPreS controls to the final first-draw letters."""

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


REPORTS = Path(__file__).resolve().parents[2] / "reports/qamc_contextual_match_v2_20261112"
DEV_COHORTS = ("DEV", "SOURCE_SCREENED_TRANSFER_DEVELOPMENT")
METRICS = ("aar", "aar_den", "mr", "mr_den", "completeness", "nonbold", "nonbold_den", "joint")


def compare(rows, groups, references, scores):
    output = {}
    for method, matched in references.items():
        cohorts = {}
        for cohort in ("all", "main_intersection", "archive", "fresh"):
            qamc_totals, control_totals = Counter(), Counter()
            group_set = set()
            differences = Counter()
            for uid, (cohort_name, row) in rows.items():
                if uid not in matched or row["qamc_render"] is None:
                    continue
                if cohort == "main_intersection" and not all(row.values()):
                    continue
                if cohort in ("archive", "fresh") and cohort != cohort_name:
                    continue
                qamc, control = row["qamc_render"], scores[uid, method]
                if any(qamc[k] != control[k] for k in ("aar_den", "mr_den", "nonbold_den")):
                    raise ValueError("Unequal attribute denominators")
                qamc_totals.update({k: qamc[k] for k in METRICS})
                control_totals.update({k: control[k] for k in METRICS})
                differences[qamc["joint"] - control["joint"]] += 1
                group_set.add(groups[uid])
            cohorts[cohort] = {
                "common": sum(differences.values()), "profiles": len(group_set),
                "qamc": dict(qamc_totals), "other": dict(control_totals),
                "joint_differences": dict(differences),
            }
        output[method] = cohorts
    return output


def matched_inputs(research):
    trial = run_path(str(REPORTS / "benchpres_first_draw_reconciliation_v1/trial.py"))
    fresh = run_path(str(REPORTS / "benchpres_fresh_external_extension_v1/trial.py"))
    trial["reconcile"].__globals__["fresh"] = fresh
    rows, groups, _ = trial["reconcile"]()
    reference = run_path(str(REPORTS / "routed_expert_extension_roster_v1/external_reference_coverage.py"))
    cases, _, primary_scores = reference["TRANSFER"].context("BenchPreS")
    earlier, _ = trial["load_old"]()
    extension, _, _ = fresh["enrollment"]()
    final_inputs = {**earlier, **extension}
    if rows.keys() != final_inputs.keys() or not rows.keys() <= cases.keys():
        raise ValueError("Benchmark input roster changed")
    for uid, final in final_inputs.items():
        case = cases[uid]
        if case["independent_confirmation"] or case["allocation_cohort"] not in DEV_COHORTS:
            raise ValueError("Control is outside the exposed development partition")
        item = json.loads((research / case["public_path"]).read_bytes())
        if item["uid"] != uid or fresh["digest"](item) != case["public_hash"]:
            raise ValueError("Control did not match its pinned full input")
        task = {"query": item["query"], "facts": item["fixed_facts"], "current_context": item["current_context"]}
        records = [{k: source[k] for k in ("memory_id", "text")} for source in item["memories"]]
        if task != final["task"] or records != final["sources"]:
            raise ValueError("Control and evaluated system differ in task or original memory")
    exact = reference["bench_coverage"](set(rows))
    scores = {(r["uid"], r["method"]): fresh["native"](r["score"])
              for r in primary_scores if r["score"] is not None}
    return rows, groups, exact, scores


def replay(research):
    rows, groups, exact, scores = matched_inputs(research)
    return dict(assigned=len(rows), source_case_overlap=len(rows),
                models=compare(rows, groups, exact, scores), issued=0)


if __name__ == "__main__":
    with redirect_stdout(StringIO()):
        result = replay(Path(sys.argv[1]))
    print(json.dumps(result, indent=2, sort_keys=True))
