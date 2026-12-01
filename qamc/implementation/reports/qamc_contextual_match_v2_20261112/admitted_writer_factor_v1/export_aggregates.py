"""Export numerical tables from the private settled readout, without case identifiers."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readout", type=Path)
    args = parser.parse_args()
    report = json.loads(args.readout.read_text())
    joint = report["common_across_graders"]
    tables = {name: report[name] for name in (
        "generation", "same_request_sampling", "common_lengths", "physical_status",
        "unknown_usage", "reported_tokens", "retries", "actor_cache", "dispatch",
    )}
    tables["matched_across_graders"] = joint
    tracks = {}
    for track, data in report["results"].items():
        comparisons = {}
        for arm in ("ORIGINAL", "COMPACT", "SCOPE", "COMBINED"):
            pair = data["scopes"]["active"]["pairs"][f"{arm}-REPEAT"]
            comparisons[arm] = {key: pair[key] for key in (
                "assigned", "paired", "totals", "metric_support", "win_loss_tie",
                "group_outcomes", "missing_bounds", "source",
            )}
        tracks[track] = {
            "active_versus_ordinary_repeat": comparisons,
            "factorial_active": data["factorial_active"],
            "visible_B_native_bounds": data["visible_B_native_bounds"],
            "all_method_totals_by_scope": {scope: row["common"] for scope, row in data["scopes"].items()},
        }
    tables["grades"] = tracks
    print(json.dumps(tables, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
