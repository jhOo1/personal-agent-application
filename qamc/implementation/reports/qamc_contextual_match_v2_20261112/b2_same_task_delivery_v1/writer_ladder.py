"""Reconstruct same-task paired outcomes across the specialist's actual writer controls."""
import json
from pathlib import Path
import sys
from collections import Counter, defaultdict
from specialist_sides import analyze

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "admitted_writer_factor_v1"))
import summarize as factor

pin = factor.READ(factor.PRIVATE / "FROZEN.json")
cards, prior, _, ends = factor.collect(pin)
rows = json.loads((HERE / "PAIRED_ROWS.json").read_bytes())
controls = json.loads((HERE / "SPECIALIST_CONTROLS.json").read_bytes())
arms = ("CONSENSUS_EMPTY_NATIVE", "NATIVE", "ORIGINAL", "REPEAT", "COMPACT", "SPECIALIST_BASE", "DIET_COUNT")
cards = sorted(cards, key=lambda c: c["uid"])
families = {}
for card, row in zip(cards, rows, strict=True):
    key = json.dumps(card["task"], sort_keys=True)
    assert (families.setdefault(key, len(families)+1), card["positions"], card["stratum"]) == (
        row["family"], row["positions"], row["stratum"])
    row["scores"]["SPECIALIST_BASE"] = row["scores"]["DIET_COUNT"]
for control in controls:
    rows[control["row_index"]]["scores"]["SPECIALIST_BASE"] = control["BASE"]
for track in ("DetailedJudge", "Figure14Judge"):
    native = factor.rpe_cells(cards, prior, track)
    for card, row in zip(cards, rows, strict=True):
        uid = card["uid"]
        for arm in ("NATIVE", "ORIGINAL", "REPEAT", "COMPACT"):
            grade = native[uid, "NATIVE"]
            if arm != "NATIVE" and uid in pin["jobs"]:
                grade = factor.aggregate_cell(ends[uid, arm].get("scores", {}).get(track),
                                              card["positions"], arm, track)
            row["scores"].setdefault(arm, []).append(grade["primary"] if grade else None)
for i, row in enumerate(rows):
    if i not in {r["row_index"] for r in controls}:
        assert row["scores"]["COMPACT"] == row["scores"]["DIET_COUNT"]
eligible = [r for r in rows if all(None not in r["scores"][arm] for arm in arms)]
report = {"assigned": len(rows), "jointly_scored": len(eligible), "arms": {}}
for arm in arms:
    cells = analyze(eligible, (arm,))
    report["arms"][arm] = {s: c[arm+"/"+arm] for s, c in cells.items()}
report["compact_vs_repeat"] = {}
for stratum in ("B_only", "contains_C"):
    outcomes = Counter()
    family_net = defaultdict(int)
    for a in eligible:
        if a["stratum"] != "all_A":
            continue
        for b in eligible:
            if b["stratum"] != stratum or a["family"] != b["family"]:
                continue
            def passes(arm):
                return all(row["scores"][arm] == [row["positions"]] * 2 for row in (a, b))
            compact, repeat = passes("COMPACT"), passes("REPEAT")
            outcomes[("both" if repeat else "compact_only") if compact else
                     ("repeat_only" if repeat else "neither")] += 1
            family_net[a["family"]] += int(compact) - int(repeat)
    net = sum(family_net.values())
    remaining = [net - value for value in family_net.values()]
    report["compact_vs_repeat"][stratum] = {
        "outcomes": dict(outcomes), "omit_one_exact_task_net": [min(remaining), max(remaining)]}
print(json.dumps(report, indent=2))
