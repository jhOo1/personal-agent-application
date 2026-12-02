"""Compare terminal letter deliveries to the archived, same-task reference policies."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and os.environ.get("LETTER_REFERENCE_ENV") != "1":
    launcher = (HERE / "trial.sh").read_text()
    entry = 'script="$1/direct_letter.py"'
    if launcher.count(entry) != 1:
        raise RuntimeError("Registered environment launcher changed")
    os.environ["LETTER_REFERENCE_ENV"] = "1"
    os.execvp("bash", ["bash", "-c", launcher.replace(entry, 'script="$1/letter_references.py"'),
                       str(HERE / "trial.sh"), *sys.argv[1:]])

from closure_comparators import offline
from composition_replay import historical_transfer
from strict_cost import usage
import direct_letter as study

REFERENCES = ("STRONG_GATE", "MEMADAPTER_FULL", "DES2GEN_FULL", "RPR_PAPER_FULL", "PAPER_SELECTIVITY")
COLUMNS = ("realized", "applicable", "misapplied", "inapplicable", "completeness")


def study_rows(baseline, result_paths):
    by_arm = {"GENERAL_ONE": baseline}
    for path, reg, arms in result_paths:
        result = study.READ(path)
        study.require(result["freeze"] == reg["freeze"], "Unregistered terminal result")
        for arm in arms:
            rows = [r for r in result["rows"] if r["method"] == arm]
            by_arm[arm] = {r["uid"]: r for r in rows}
            study.require(len(rows) == len(baseline) and by_arm[arm].keys() == baseline.keys(),
                          "Invalid method coverage")
    cells = {}
    for arm, rows in by_arm.items():
        for uid, row in rows.items():
            if row["actor_status"] == "OK":
                study.require(study.sha(row["answer"]) == row["answer_sha256"], "Unbound final letter")
            cells[uid, arm] = study.scored_cell({"domain": "BenchPreS"}, row, "AAR")
    return by_arm, cells


def paired_completeness(baseline, cells, uids, arm, opponent):
    differences = [cells[u, arm]["completeness"] - cells[u, opponent]["completeness"] for u in uids]
    profiles = Counter()
    for uid, diff in zip(uids, differences, strict=True):
        profiles[baseline[uid]["group"]] += diff

    def directions(values):
        return {"better": sum(v > 0 for v in values), "tie": sum(v == 0 for v in values),
                "worse": sum(v < 0 for v in values)}

    protected = [u for u in uids if cells[u, opponent]["completeness"] == 5]
    return {"letters": directions(differences), "profiles": directions(profiles.values()),
            "opponent_perfect": len(protected),
            "retained_perfect": sum(cells[u, arm]["completeness"] == 5 for u in protected)}


def joint_success(cell):
    return (cell["realized"] == cell["applicable"] and cell["misapplied"] == 0
            and cell["completeness"] == 5)


def delivery_changes(cells, uids, arm, opponent):
    # One vote per whole letter. A mixed change has improvements and regressions.
    outcomes = Counter()
    for uid in uids:
        left, right = cells[uid, arm], cells[uid, opponent]
        deltas = (left["realized"] - right["realized"], right["misapplied"] - left["misapplied"],
                  left["completeness"] - right["completeness"])
        up, down = any(v > 0 for v in deltas), any(v < 0 for v in deltas)
        category = {(False, False): "same", (True, False): "improved", (False, True): "regressed",
                    (True, True): "mixed"}[up, down]
        outcomes[category] += 1
    return dict(outcomes)


def reference_table(baseline, cells, arms, name, archive):
    included = []
    for uid in baseline:
        stored = archive.get((uid, name))
        if stored is None:
            continue
        values = [stored[k] for k in ("primary", "positions", "MR", "MR_denominator", "completeness")]
        ref = dict(zip(COLUMNS, values, strict=True))
        study.require(ref["applicable"] == cells[uid, "GENERAL_ONE"]["applicable"] and
                      ref["inapplicable"] == cells[uid, "GENERAL_ONE"]["inapplicable"] and
                      1 <= ref["completeness"] <= 5, "Nonmatching letter preference slots")
        if all(cells[uid, arm] is not None for arm in arms):
            included.append(uid)
            cells[uid, name] = ref
    all_arms = (*arms, name)
    totals = {arm: {k: sum(cells[uid, arm][k] for uid in included) for k in COLUMNS} for arm in all_arms}
    paired = {arm: paired_completeness(baseline, cells, included, arm, name) for arm in arms}
    return {"assigned": len(baseline), "reference_available": sum(archive.get((u, name)) is not None for u in baseline),
            "common": len(included), "common_profiles": len({baseline[u]["group"] for u in included}),
            "totals": totals, "completeness_vs_reference": paired,
            "all_three_perfect": {arm: sum(joint_success(cells[u, arm]) for u in included) for arm in all_arms}}


def costs(directory, stage_counts):
    result = {}
    for stage, counts in stage_counts.items():
        physical = [study.READ(p) for p in (directory / stage / "visible").glob("*/record.json")]
        study.require(len(physical) == counts["new_distinct"], "Physical stage incomplete")
        result[stage] = usage(physical)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("direct", "four"))
    phase = parser.parse_args().phase
    sys.addaudithook(offline)
    bundle = study.setup()
    baseline = bundle[3]
    direct = study.READ(study.REG)
    paths = [(study.SETTLED, direct, ("DIRECT",))]
    if phase == "four":
        paths.append((study.review.SETTLED, study.READ(study.review.REG), ("ORDINARY", "RECIPIENT")))
    by_arm, cells = study_rows(baseline, paths)
    cards = {u: {"domain": "BenchPreS"} for u in baseline}
    archive, _ = historical_transfer(cards)
    tables = {ref: reference_table(baseline, cells, by_arm, ref, archive) for ref in REFERENCES}
    actual_cost = costs(study.RUN, study.READ(study.SETTLED)["stage_counts"])
    if phase == "four":
        review_cost = costs(study.review.RUN, study.READ(study.review.SETTLED)["stage_counts"])
        actual_cost = {"direct_writing": actual_cost, "paired_revision": review_cost}
    common = [u for u in baseline if all(cells[u, arm] is not None for arm in by_arm)]
    paired = {arm + "_vs_" + opponent: paired_completeness(baseline, cells, common, arm, opponent)
              for i, arm in enumerate(by_arm) for opponent in list(by_arm)[:i]}
    changes = {arm + "_vs_" + opponent: delivery_changes(cells, common, arm, opponent)
               for i, arm in enumerate(by_arm) for opponent in list(by_arm)[:i]}
    print(json.dumps({"phase": phase, "references": tables, "common_study_letters": len(common),
                      "whole_letter_tradeoffs": changes,
                      "within_study_completeness": paired, "new_physical_cost": actual_cost},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
