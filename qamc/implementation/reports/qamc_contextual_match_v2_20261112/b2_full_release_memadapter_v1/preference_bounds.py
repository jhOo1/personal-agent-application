"""Bound item-level gains from paired native task totals on the archived MemAdapter comparison."""
from collections import Counter
import json
from runpy import run_path

from readout import ARM, CANDIDATE, HERE, PRIVATE, SUPPLEMENT, iter_release_cards, read, records, sha


def bounds():
    formulas = run_path(str(HERE.parent / "b2_packet_state_policy_v1/position_bounds.py"))
    formulas["verify_formula"]()
    reg = read(HERE / "REGISTRATION.json")
    donors = read(PRIVATE / "supplemental_memadapter_receipts.json")
    if sha(donors) != reg["historical_assignment_index"]:
        raise ValueError("Archive assignments changed")
    tracks = ("DetailedJudge", "Figure14Judge")
    paired = []
    for card in iter_release_cards("rpeval"):
        if card["uid"] not in donors:
            continue
        a = records(card, CANDIDATE, PRIVATE, reg["first_evaluation"], reg["first_generation"], None)
        b = records(card, ARM, SUPPLEMENT, sha(reg), None, sha(a))
        labels = Counter(card["reference"]["intent_type"])
        n = len(card["sources"])
        if set(labels) - set("ABC") or sum(labels.values()) != n:
            raise ValueError("Invalid author labels for a multi-preference task")
        item = {"n": n, "labels": labels, "shared": False}
        for track in tracks:
            sides = [(r["scores"] or {}).get(track, {}).get("matched") for r in (a, b)]
            if None in sides:
                break
            item[track] = sides
        else:
            paired.append(item)
    base = read(HERE.parent / "b2_full_release_evaluation_v1/MEMADAPTER_COVERAGE.json")
    by_track = {}
    for track in tracks:
        common = base["coverage"]["all/" + track]
        scores = [sum(row[track][i] for row in paired) for i in (0, 1)]
        if (len(paired), sum(r["n"] for r in paired), scores) != (
                common["paired_rows"], common["paired_positions"], [common["candidate_match"], common["memadapter_match"]]):
            raise ValueError("Joint totals differ from released pairwise coverage")
        by_track[track] = {group: formulas["analyze"](paired, track, group)
                           for group in ("A", "B", "C", "BC", "ABC")}
    return {"assigned_tasks": len(donors), "paired_tasks": len(paired),
            "source": "Historical first draws only, both rubric totals required for both arms.",
            "tracks": by_track}


if __name__ == "__main__":
    print(json.dumps(bounds(), indent=2, sort_keys=True))
