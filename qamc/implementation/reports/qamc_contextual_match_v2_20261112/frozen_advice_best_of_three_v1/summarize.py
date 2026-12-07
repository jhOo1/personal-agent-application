"""Publish aggregate paired results without any private task or answer text."""
import json
import sys
from collections import Counter
from pathlib import Path


def compare(rows, track_index):
    common = Counter()
    differences = []
    lower = upper = 0
    for row in rows:
        frozen, selected, first, oracle = (
            row[name][track_index] for name in ("frozen", "selected", "first", "oracle")
        )
        positions = row["positions"]
        assert all(value is None or 0 <= value <= positions for value in (frozen, selected, first, oracle))
        lower += (frozen or 0) - (positions if selected is None else selected)
        upper += (positions if frozen is None else frozen) - (selected or 0)
        if None not in (frozen, selected, first):
            common.update(
                tasks=1, positions=positions, frozen=frozen, selected=selected, first=first,
                wins=frozen > selected, losses=frozen < selected, ties=frozen == selected,
                frozen_whole=frozen == positions, selected_whole=selected == positions,
                first_whole=first == positions,
            )
            differences.append(frozen - selected)
        if None not in (oracle, frozen, selected):
            assert oracle >= selected
            common.update(oracle_tasks=1, oracle_positions=positions, oracle=oracle,
                          oracle_matched_frozen=frozen, oracle_matched_selected=selected)
    leave_one_out = [sum(differences) - d for d in differences]
    return {
        "common": common,
        "all_assigned_frozen_minus_selected": [lower, upper],
        "leave_one_common_group_out": [min(leave_one_out), max(leave_one_out)] if leave_one_out else None,
    }


def stage_usage(directory):
    counts = Counter()
    for path in (directory / "visible").glob("*/record.json"):
        record = json.loads(path.read_bytes())
        counts[record["status"]] += 1
        if record["status"] == "OK":
            assert record["returned_models"] == ["qwen3.8-flash"]
        if record.get("usage"):
            counts["tokens"] += record["usage"]["total_tokens"]
        else:
            counts["usage_unknown"] += 1
    return counts


study = Path(__file__).resolve().parent
run = Path(sys.argv[1]) / "runs" / study.parent.name / study.name
data = json.loads((run / "private/SETTLED.json").read_bytes())
rows = list(data["rows"].values())
print(json.dumps({
    "assigned": len(rows),
    "eligible_groups": data["eligible_groups"],
    "choices": Counter(row["chosen"] for row in rows),
    "invalid": data["invalid"],
    "cost": {stage: stage_usage(run / stage) for stage in data["stats"]},
    "results": {track: compare(rows, index) for index, track in enumerate(("Detailed", "Figure14"))},
}, indent=2))
