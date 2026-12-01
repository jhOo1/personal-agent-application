"""Paired measurements for the empty-evidence B2 writer and its two input ablations."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "b2_writer_depth_selection_v1"))
from score_replay import PRIVATE, scored_cell, TRACKS, digest, read, fixed_panel

BROAD = ("INCUMBENT", "DIRECT")
REPEATS = ("PAIR_ORDINARY", "PAIR_NOPLAN", "PAIR_DIRECT")


def summarize(uids, cards, rows, arms, track):
    valid = Counter()
    sums = {a: Counter() for a in arms}
    support = {a: Counter() for a in arms}
    lengths = {a: [] for a in arms}
    grouped_deltas = defaultdict(int)
    by_direct_wire = defaultdict(list)
    unit_outcomes = Counter()
    gain_low = gain_high = total_common = 0
    field = {"DetailedJudge": "match", "Figure14Judge": "match",
             "AAR": "completeness", "FR1": "passed"}[track]
    for u in uids:
        card = cards[u]
        cells = [scored_cell(card, rows[u,a], track) for a in arms]
        for a, cell in zip(arms, cells):
            if cell is not None:
                valid[a] += 1
        # Worst-case missing-data envelope for first to last arm difference.
        if field == "match":
            maximum, minimum = card["positions"], 0
        elif field == "completeness":
            maximum, minimum = 5, 1
        else:
            maximum, minimum = 1, 0
        left, right = cells[0], cells[-1]
        same_delivery_and_grade = (not card["active"] and arms == BROAD)
        if not same_delivery_and_grade:
            gain_low += (right[field] if right is not None else minimum) - (left[field] if left is not None else maximum)
            gain_high += (right[field] if right is not None else maximum) - (left[field] if left is not None else minimum)
        if any(c is None for c in cells):
            continue
        total_common += 1
        for a, cell in zip(arms, cells):
            sums[a].update(cell)
            support[a].update(cell.keys())
            lengths[a].append(len(rows[u, a]["answer"]))
        delta = right[field] - left[field]
        grouped_deltas[card["group"]] += delta
        if card["active"]:
            # Repeated tasks can share an answer, but have different scoring targets.
            # Report each distinct task input once in this development sensitivity.
            scale = card["positions"] if field == "match" else 1
            by_direct_wire[card["task_sha256"]].append(delta / scale)
        unit_outcomes["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    return {"assigned": len(uids), "valid": valid, "common": total_common, "common_totals": sums,
            "common_field_counts": support, "first_to_last_task_comparison": unit_outcomes,
            "first_to_last_group_comparison": Counter("win" if x > 0 else "loss" if x < 0 else "tie"
                                                     for x in grouped_deltas.values()),
            "first_to_last_assigned_delta_bounds": [gain_low, gain_high],
            "active_distinct_current_tasks_common": len(by_direct_wire),
            "active_equal_current_task_average_change": (mean(mean(v) for v in by_direct_wire.values())
                                                        if by_direct_wire else None),
            "common_median_delivered_characters": {a: median(v) if v else None for a,v in lengths.items()}}


def main():
    private = PRIVATE.parent.parent / HERE.name / "private"
    p = read(private / "TRIAL_FROZEN.json")
    d = read(private / "SETTLED.json")
    cards = p["cards"]
    if digest(p) != d["freeze"] or d["freeze"] != read(HERE / "REGISTRATION.json")["freeze"]:
        raise ValueError("Frozen input does not match the deployment")
    rows = {(r["uid"], r["method"]): r for r in d["rows"]}
    if len(rows) != len(d["rows"]) or len(cards) != 216:
        raise ValueError("Missing or duplicated task or method")
    _, league, _ = fixed_panel()
    panels = {}
    for domain, tracks in TRACKS.items():
        assigned = [u for u,c in cards.items() if c["domain"] == domain]
        active = [u for u in assigned if cards[u]["active"]]
        groups = {"all": assigned, "triggered": active, "concurrent": [u for u in p["selected"] if u in active]}
        if domain == "RPEval":
            groups["old_league"] = list(league)
            groups["old_league_empty_all_A"] = [u for u in active if u in league and cards[u]["stratum"] == "all_A"]
            if len(groups["old_league_empty_all_A"]) != 51:
                raise ValueError("Historical diagnosis panel changed")
        for track in tracks:
            panels[domain + "/" + track] = results = {}
            for name, members in groups.items():
                arms = REPEATS if name == "concurrent" else BROAD
                for stratum in ["pooled", *sorted({cards[u]["stratum"] for u in members})]:
                    subset = [u for u in members if stratum == "pooled" or cards[u]["stratum"] == stratum]
                    results[name + "/" + stratum] = summarize(subset, cards, rows, arms, track)
    out = {"freeze": d["freeze"], "panels": panels}
    (HERE / "MEASUREMENTS.json").write_text(json.dumps(out, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
