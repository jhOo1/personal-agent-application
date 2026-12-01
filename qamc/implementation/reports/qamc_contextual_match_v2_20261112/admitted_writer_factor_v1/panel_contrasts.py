"""Quantify what would be visible in nine sources, and where putative repairs occurred."""
import json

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


def main():
    cards, prior, _, ends = collect(READ(PRIVATE / "FROZEN.json"))
    active = [c for c in cards if (c["uid"], "ORIGINAL") in ends]
    output = {}
    for track in metrics.RPE_METRICS["TRACKS"]:
        cells = rpe_cells(cards, prior, track)
        for c in active:
            for arm in WRITERS:
                grade = ends[c["uid"], arm].get("scores", {}).get(track)
                cells[c["uid"], arm] = aggregate_cell(grade, c["positions"], arm, track)
        common = [c for c in active if all(cells[c["uid"], a] for a in (*WRITERS, "NATIVE"))]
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
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
