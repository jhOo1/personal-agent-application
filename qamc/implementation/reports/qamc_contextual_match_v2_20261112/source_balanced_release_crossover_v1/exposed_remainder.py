"""Count exposed RPEval source groups outside the development and stage-check panels."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def inventory(research):
    runs = research / "runs" / HERE.parent.name
    archive = research / "reports" / HERE.parent.name
    manifest = read(archive / "rpeval_formal_multi_coverage_v1/MANIFEST_300.json")
    author = {row["uid"]: row for row in manifest}
    assert len(author) == len(manifest) == 300
    assert all(row["benchmark"] == "rpeval" and not row["independent_confirmation"]
               for row in manifest)
    historical = read(archive / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
    older = {row["uid"]: row["source_group"] for row in historical}
    assert len(older) == len(historical) and older.keys() == author.keys()
    for feature in ("analysis_group_id", "census_group_id"):
        assert older == {uid: row[feature] for uid, row in author.items()}

    def groups(path, partition=None):
        return {uid: row["group"] for uid, row in read(path)["cards"].items()
                if row["domain"] == "RPEval" and (partition is None or row["partition"] == partition)}

    main = groups(runs / "b2_direct_packet_v1/private/FROZEN.json")
    phase = groups(runs / "unified_development_panel_v1/private/FROZEN.json", "phase_check")
    typical = set(read(runs / "b2_typical_unrun_v1/private/panel.json")["uids"])
    wide = {uid: row["group"] for uid, row in
            read(runs / "figure17_memgate_wide_v1/private/FROZEN.json")["cards"].items()}
    assert len(wide) == 178 and len(main) == 151 and len(phase) == 25 and len(typical) == 34
    for panel in (main, phase, wide):
        assert panel.keys() <= older.keys() and all(older[uid] == group for uid, group in panel.items())
    assert not set(main.values()) & set(phase.values())
    blocked_groups = set(phase.values()) | {older[uid] for uid in typical if uid in older}
    result = {}
    for name, dataset in (("archived_figure17", wide), ("author_multi", older)):
        outside = {uid: group for uid, group in dataset.items() if group not in set(main.values())}
        allowed = {uid: group for uid, group in outside.items() if group not in blocked_groups}
        assert not allowed.keys() & (typical | phase.keys() | main.keys())
        result[name] = dict(
            assigned=len(dataset), assigned_groups=len(set(dataset.values())),
            outside_main=len(outside), outside_main_groups=len(set(outside.values())),
            exact_phase_overlap=len(outside.keys() & phase.keys()),
            exact_typical_overlap=len(outside.keys() & typical),
            removed_protected_groups=len(set(outside.values()) & blocked_groups),
            rows_remaining=len(allowed), groups_remaining=len(set(allowed.values())),
        )
        if name == "author_multi":
            result[name]["remaining_track_counts"] = dict(Counter(author[uid]["track"] for uid in allowed))
    return dict(main_tasks=len(main), main_groups=len(set(main.values())),
                stage_check_rpe_tasks=len(phase), stage_check_rpe_groups=len(set(phase.values())),
                cohorts=result, issued=0)


if __name__ == "__main__":
    result = inventory(Path(sys.argv[1]))
    if result != read(HERE / "EXPOSED_REMAINDER.json"):
        raise ValueError("Source inventory differs from the recorded counts")
    print(json.dumps(result, indent=2, sort_keys=True))
