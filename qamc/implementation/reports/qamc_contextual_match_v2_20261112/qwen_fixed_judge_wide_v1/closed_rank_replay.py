"""Replay the existing B>C>A rescue signal on the archived Figure 17 writer endpoints."""
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

from closed_history_recovery import count


def replay(research):
    base = "qamc_contextual_match_v2_20261112"
    reports = research / "reports" / base
    runs = research / "runs" / base
    rows = json.loads((reports / "rpeval_formal_multi_coverage_v1/RESULT_ROWS.json").read_bytes())
    ranks = {r["uid"]: [a["ipe_order"] for a in r["aggregation"]]
             for r in rows if r["method"] == "RPR_PAPER_FULL" and "aggregation" in r}
    panels = []
    for name in ("qwen_fixed_judge_wide_v1", "figure17_memgate_wide_v1"):
        data = json.loads((runs / name / "private/SETTLED.json").read_bytes())["rows"]
        panels.append({r["uid"]: r for r in data})
    qwen, gpt = panels
    assert qwen.keys() == gpt.keys() and len(qwen) == 178
    cards = json.loads((runs / "unified_development_panel_v1/private/FROZEN.json").read_bytes())["cards"]
    allowed = {u for u,c in cards.items() if c["domain"] == "RPEval" and c["partition"] == "development"}
    assert len(allowed) == 151
    result = defaultdict(Counter)
    groups = defaultdict(set)
    for uid, row in qwen.items():
        if uid not in allowed:
            continue
        orders = ranks[uid]
        assert len(orders) == row["positions"]
        assert row["history_open"] == any(o.startswith("C") for o in orders)
        if row["history_open"]:
            continue
        cell = (row["stratum"], "reopen" if "BCA" in orders else "stay_closed")
        out = result[cell]
        groups[cell].add(row["group"])
        out["assigned"] += 1
        delta = []
        for panel in panels:
            assert all(row[k] == panel[uid][k] for k in ("group","stratum","positions","history_open"))
            for track in ("DetailedJudge", "Figure14Judge"):
                keep, full = [count(panel[uid], a, track) for a in ("NATIVE", "FULL")]
                if keep is not None and full is not None:
                    delta.append(full - keep)
        if len(delta) < 4:
            continue
        out["common"] += 1
        out["positions"] += row["positions"]
        for name, d in zip(("qwen_detailed", "qwen_fig14", "gpt_detailed", "gpt_fig14"), delta):
            out[name + "_full_minus_empty"] += d
        out["four_track_no_loss_gain_each_judge"] += min(delta) >= 0 and max(delta[:2]) > 0 and max(delta[2:]) > 0

    return {"/".join(k): dict(source_groups=len(groups[k]), **v) for k,v in sorted(result.items())}


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
