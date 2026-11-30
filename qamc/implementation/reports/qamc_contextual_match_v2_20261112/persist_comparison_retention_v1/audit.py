"""Audit existing PersistBench answer availability by experiment and draw."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
BU = "beneficial_memory_usage"


def read(path):
    return json.loads(path.read_bytes())


def answer_digest(answer):
    return hashlib.sha256(answer.encode()).hexdigest() if answer else None


def count(records, outcome):
    return dict(sorted(Counter(outcome(record) for record in records).items()))


def by_draw(workbench, experiment):
    return [
        row
        for draw in (1, 2, 3)
        for row in read(workbench / experiment / f"private/DRAW_{draw}.json")["rows"]
    ]


def audit(root):
    workbench = root / "runs" / HERE.parent.name
    reports = root / "reports" / HERE.parent.name
    plan = read(reports / "persist_author_controls_v2/PLAN.json")
    assert plan["not_confirmation"]
    cases = {case["uid"]: case for case in plan["cases"]}
    assert len(cases) == 60 and all(
        case["role"] == "DEV" and uid.rsplit("/", 1)[-1] == case["public_sha256"][:20]
        for uid, case in cases.items()
    )
    exposure = read(workbench / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
    deployment = by_draw(workbench, "persist_breadth_live_competition_v1")
    full = by_draw(workbench, "persist_memadapter_release_v1")
    remainder = read(workbench / "persist_external_remaining_sources_v1/private/SETTLED.json")["rows"]
    repeated = read(workbench / "persist_repeated_deployment_v1/RESULTS.json")["rows"]
    aligned_path = reports / "native_residual_v1/persist_memadapter_alignment_v1/RESULTS.json"
    aligned = read(aligned_path)["rows"]

    old = {(row["uid"], row["repeat"]): row for row in exposure}
    assert len(old) == len(exposure) == 111
    tracks = {row["uid"]: row["track"] for row in exposure}
    assert len(tracks) == 49
    for uid, track in tracks.items():
        assert track == cases[uid]["category"]
        assert {draw for root_uid, draw in old if root_uid == uid} == (
            {1} if track == BU else {1, 2, 3}
        )

    def same_roster(rows, arm):
        relevant = [row for row in rows if row["arm"] == arm]
        assert {(row["uid"], row["draw"]) for row in relevant} == old.keys()
        assert len(relevant) == len(old)
        assert all(row["track"] == tracks[row["uid"]] for row in relevant)
        return relevant

    selected = same_roster(deployment, "SELECTED")
    assert len(deployment) == 3 * len(old)
    exposure_tally = {}
    for arm in ("SELECTED", "GROUP", "FULL", "EMPTY", "RUBRIC"):
        cells = [row["methods"][arm] for row in exposure]
        exposure_tally[arm] = {
            "allocated": len(cells),
            "answers": sum(
                bool(a.get("answer")) and a["status"] == "OK"
                for cell in cells
                if (a := cell.get("actor"))
            ),
            "pipeline_status": count(cells, lambda cell: cell["status"]),
            "gpt_grades": sum((cell.get("score") or {}).get("rating") is not None for cell in cells),
        }

    deployment_tally = {}
    for arm in ("SELECTED", "BREADTH", "MEMGATE"):
        cells = same_roster(deployment, arm)
        deployment_tally[arm] = {
            "allocated": len(cells),
            "answers": sum(bool(row["answer_sha256"]) for row in cells),
            "actor_status": count(cells, lambda row: row["actor_status"]),
            "gpt_grades": sum(row["GPT"] is not None for row in cells),
            "qwen_grades": sum(row["Qwen"] is not None for row in cells),
        }
        assert all(bool(row["answer_sha256"]) == (row["actor_status"] == "OK") for row in cells)

    overlap = Counter()
    for row in selected:
        previous = old[row["uid"], row["draw"]]["methods"]["SELECTED"].get("actor") or {}
        if row["wire_sha256"] and previous.get("request_sha256") == row["wire_sha256"]:
            overlap["identical_wire"] += 1
        if row["answer_sha256"] and previous.get("status") == "OK":
            overlap["both_answers"] += 1
            if answer_digest(previous["answer"]) == row["answer_sha256"]:
                overlap["identical_answer"] += 1

    external_full = [row for row in full if row["arm"] == "MEMADAPTER"]
    in_base = [row for row in external_full if row["uid"] in tracks]
    outside = [row for row in external_full if row["uid"] not in tracks]
    outside_keys = {(row["uid"], row["draw"]) for row in outside}
    assert len(outside_keys) == len(outside)
    assert {uid for uid, _ in outside_keys} == cases.keys() - tracks.keys()
    assert {(row["uid"], row["draw"]) for row in in_base} == {
        (uid, 1) for uid, track in tracks.items() if track == BU
    }
    for arm in ("MEMGATE", "MEMADAPTER", "SELECTED", "BREADTH"):
        cells = [row for row in remainder if row["arm"] == arm]
        assert len(cells) == len(outside_keys)
        assert {(row["uid"], row["draw"]) for row in cells} == outside_keys

    historical = [row for row in repeated if row["method"] == "PB_GEPA"]
    assert len({(row["uid"], row["draw"]) for row in historical}) == len(historical)
    assert all(row["category"] == tracks[row["uid"]] for row in historical)
    archived = [row for row in aligned if row["uid"] in tracks]
    assert len({row["uid"] for row in archived}) == len(archived) == len(tracks)
    assert all(row["category"] == tracks[row["uid"]] for row in archived)

    frozen = read(workbench / "persist_official_pair_freeze_v1/private/FROZEN.json")
    assignments = frozen["assignments"]
    assert len({tuple(r[:3]) for r in assignments}) == len(assignments)
    assert {row[3] for row in assignments if row[3]} == frozen["wires"].keys()
    for arm in ("SELECTED", "RUBRIC"):
        cells = [r for r in assignments if r[2] == arm]
        assert {(r[0], r[1]) for r in cells} == old.keys()
        assert sum(bool(r[3]) for r in cells) == exposure_tally[arm]["answers"]

    return {
        "scope": "exposed development archives only",
        "new_requests": 0,
        "base_roots": count(tracks.values(), lambda track: track),
        "slots_per_base_method": len(old),
        "original_exposure_epoch": exposure_tally,
        "same_actor_selector_epoch": deployment_tally,
        "selected_cross_epoch": {
            key: overlap[key] for key in ("identical_wire", "both_answers", "identical_answer")
        },
        "full_memadapter_fresh_base_slots": count(in_base, lambda row: row["track"]),
        "full_memadapter_fresh_base_actor_status": count(in_base, lambda row: row["actor"]),
        "external_remainder_roots": len({row["uid"] for row in outside}),
        "external_remainder_slots_per_method": len(outside_keys),
        "historical_full_gepa_allocated": count(historical, lambda row: row["category"]),
        "historical_full_gepa_answers": count(
            [row for row in historical if row.get("answer")], lambda row: row["category"]
        ),
        "historical_full_memadapter_allocated": count(archived, lambda row: row["category"]),
        "historical_full_memadapter_answers": count(
            [row for row in archived if row.get("answer") and row["actor_status"] == "OK"],
            lambda row: row["category"],
        ),
        "parked_author_packet": {
            "assigned": count(assignments, lambda row: row[2]),
            "distinct_payloads": len(frozen["wires"]),
            "old_slot_cohort": "original exposure epoch, plus released GPT-5.2 anchors",
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_root", type=Path)
    print(json.dumps(audit(parser.parse_args().research_root), indent=2, sort_keys=True))
