"""Quantify what would be visible in nine sources, and where putative repairs occurred."""
import json
from collections import Counter, defaultdict
from math import comb, isclose

from panel_resolution import grouped
from summarize import PRIVATE, READ, WRITERS, aggregate_cell, collect
from wide_summary import metrics, rpe_cells


def gains(cards, cells, arm):
    diffs = [cells[c["uid"], arm]["primary"] - cells[c["uid"], "REPEAT"]["primary"] for c in cards]
    return {
        "tasks": len(cards), "groups": len({c["group"] for c in cards}),
        "positions": sum(c["positions"] for c in cards),
        "gain": sum(max(0, d) for d in diffs), "loss": sum(max(0, -d) for d in diffs),
        "task_win_tie_loss": [sum(d > 0 for d in diffs), diffs.count(0), sum(d < 0 for d in diffs)],
    }


def joint_pilot(groups, size):
    # The same task supplies both grades. Within-source grade differences stay paired.
    distributions = [Counter({(0, 0): 1.0})] + [Counter() for _ in range(size)]
    for previous, differences in enumerate(groups.values()):
        source = Counter(differences)
        for k in range(min(previous + 1, size), 0, -1):
            for (d, f), mass in distributions[k - 1].items():
                for (dx, fx), count in source.items():
                    distributions[k][d + dx, f + fx] += mass * count / len(differences)
    table = distributions[size]
    normalizer = comb(len(groups), size)
    if not isclose(sum(table.values()), normalizer):
        raise ValueError("Joint source sampling weights do not sum to one")
    return {
        "both_ahead": sum(v for (d, f), v in table.items() if d > 0 and f > 0) / normalizer,
        "any_behind": sum(v for (d, f), v in table.items() if d < 0 or f < 0) / normalizer,
        "detailed_ahead": sum(v for (d, f), v in table.items() if d > 0) / normalizer,
        "figure14_ahead": sum(v for (d, f), v in table.items() if f > 0) / normalizer,
    }


def main():
    cards, prior, _, ends = collect(READ(PRIVATE / "FROZEN.json"))
    active = [c for c in cards if (c["uid"], "ORIGINAL") in ends]
    output = {}
    compact_by_frame = {}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells = rpe_cells(cards, prior, track)
        for c in active:
            for arm in WRITERS:
                grade = ends[c["uid"], arm].get("scores", {}).get(track)
                cells[c["uid"], arm] = aggregate_cell(grade, c["positions"], arm, track)
        common = [c for c in active if all(cells[c["uid"], a] for a in (*WRITERS, "NATIVE"))]
        compact_by_frame[track] = {c["uid"]: cells[c["uid"], "COMPACT"]["primary"] -
                                   cells[c["uid"], "REPEAT"]["primary"] for c in common}
        trials = {}
        for arm in ("COMPACT", "SCOPE", "COMBINED", "ORIGINAL"):
            subs = {}
            for name, exact in (("earlier_IPE_exact", True), ("earlier_IPE_not_exact", False)):
                group = [c for c in common if bool(cells[c["uid"], "NATIVE"]["full_match"]) == exact]
                subs[name] = gains(group, cells, arm)
            rows = [(c["group"], cells[c["uid"], arm]["primary"] - cells[c["uid"], "REPEAT"]["primary"])
                    for c in common]
            sizes = [k for k in (9, 18) if k <= len({g for g, _ in rows})]
            subs["pilot_against_REPEAT"] = grouped(rows, sizes) if sizes else None
            trials[arm] = subs
        output[track] = trials
    detailed, figure = (compact_by_frame[t] for t in ("DetailedJudge", "Figure14Judge"))
    groups = defaultdict(list)
    for c in active:
        u = c["uid"]
        if u in detailed and u in figure:
            groups[c["group"]].append((detailed[u], figure[u]))
    output["joint_compact_repeat_pilot"] = {
        "common_tasks": sum(map(len, groups.values())), "groups": len(groups),
        "samples": {k: joint_pilot(groups, k) for k in (9, 18) if k <= len(groups)},
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
