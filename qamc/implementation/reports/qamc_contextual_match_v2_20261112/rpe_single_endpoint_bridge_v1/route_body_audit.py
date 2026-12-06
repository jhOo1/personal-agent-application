"""Development-only replay on the original single-preference bridge's private RESULTS.json."""
import argparse
from collections import Counter
import json
from pathlib import Path

TASK, RP, DES, MEM = "TASK_ONLY", "RPR_PAPER_FULL", "DES2GEN_FULL", "MEMADAPTER_FULL"
BODIES = (TASK, RP, DES, MEM)


def audit(rows):
    if len(rows) != 24 or len({row["uid"] for row in rows}) != 24:
        raise ValueError("Expected original 24 assignments")
    counts = Counter()
    by_label = {}
    route_scores = {}
    for row in rows:
        if row["route"] not in (RP, TASK):
            raise ValueError("Unexpected route")
        scores = row["scores"]
        if scores["IPE_C"] != scores[row["route"]]:
            raise ValueError("IPE-C score differs from selected endpoint")
        if any(scores[key] is None for key in BODIES):
            counts["missing"] += 1
            continue
        v = {key: scores[key]["matched"] for key in BODIES}
        if any(value not in (0, 1) for value in v.values()):
            raise ValueError("Expected a single preference")
        base = v[row["route"]]
        if base:
            kind = "route_pass"
        elif max(v[TASK], v[RP]):
            kind = "other_endpoint_pass"
        elif v[DES] or v[MEM]:
            kind = "external_body_only"
        else:
            kind = "all_fail"
        by_label.setdefault(row["label"], Counter())[kind] += 1
        counts[kind] += 1
        for key in BODIES:
            # Sensitivity: replace only the task-only branch, even if its no-history
            # protection was correct. External paths can themselves expose history.
            selected = v[RP] if row["route"] == RP else v[key]
            route_scores.setdefault(key, Counter())[f"{base}{selected}"] += 1
    return dict(counts=counts, by_role=by_label, replacement_on_task_branch=route_scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_results", type=Path)
    rows = json.loads(parser.parse_args().original_results.read_text())["rows"]
    print(json.dumps(audit(rows), indent=2, sort_keys=True))
