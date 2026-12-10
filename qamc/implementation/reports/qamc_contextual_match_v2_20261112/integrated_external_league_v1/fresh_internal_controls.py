"""Add the IPE-C and full-history Figure 17 references to the fresh 34-task panel."""
import json
from pathlib import Path
import sys

from fresh_memgate import matched_panel


def report(research, arm):
    _, cards, final, _, tracks = matched_panel(research, archive_arm=arm)
    out = {}
    for track, scores in tracks.items():
        out[track] = {}
        for metric in next(iter(scores.values())):
            valid = [u for u, row in scores.items() if row[metric] is not None]
            paired = [u for u in valid if final[track][u]["QAMC"][metric] is not None]
            out[track][metric] = {
                "control_total": sum(scores[u][metric] for u in valid),
                "valid_tasks": len(valid),
                "valid_positions": sum(cards[u]["positions"] for u in valid),
                "paired_tasks": len(paired),
                "paired_control_total": sum(scores[u][metric] for u in paired),
                "paired_qamc_total_original_grades": sum(final[track][u]["QAMC"][metric] for u in paired),
            }
    return dict(assigned=len(cards), new_requests=0, qwen=out)


def query_only(research):
    # Reconstruct the anonymized family/history keys as in dominant_packet_contrast_v1/panel.py.
    _, selected, final, _, _ = matched_panel(research, archive_arm="NATIVE")
    base = Path(__file__).resolve().parent.parent
    cards = json.loads((research / "runs" / base.name / "b2_direct_packet_v1/private/FROZEN.json").read_bytes())["cards"]
    entries = json.loads((base / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
    scores = {}
    for row in entries:
        key = (row["task"], row["task_history"])
        assert key not in scores or scores[key]["scores"]["empty"] == row["scores"]["empty"]
        scores[key] = row
    families, histories, pairs = {}, {}, {}
    for uid, card in sorted(cards.items()):
        if card["domain"] != "RPEval":
            continue
        f = families.setdefault(json.dumps(card["task"], sort_keys=True), len(families) + 1)
        h = histories.setdefault(json.dumps([card["task"], card["sources"]], sort_keys=True), len(histories) + 1)
        if uid in selected:
            for field in ("task", "sources", "positions", "stratum", "score_frames"):
                assert selected[uid][field] == card[field]
            row = scores[f, h]
            assert (row["stratum"], row["positions"]) == (card["stratum"], card["positions"])
            pairs[uid] = row["scores"]["empty"]
    assert pairs.keys() == selected.keys()
    out = {}
    for index, track in enumerate(("DetailedJudge", "Figure14Judge")):
        valid = [u for u, pair in pairs.items() if pair[index] is not None]
        out[track] = {"tasks": len(valid), "positions": sum(selected[u]["positions"] for u in valid),
                      "micro": sum(pairs[u][index] for u in valid),
                      "macro": sum(pairs[u][index] == selected[u]["positions"] for u in valid),
                      "qamc_micro": sum(final[track][u]["QAMC"]["Micro"] for u in valid),
                      "qamc_macro": sum(final[track][u]["QAMC"]["Macro"] for u in valid)}
    return dict(assigned=len(selected), new_requests=0, accuracy_only=out)


if __name__ == "__main__":
    research = Path(sys.argv[1]).resolve()
    controls = {arm: report(research, arm) for arm in ("NATIVE", "FULL")}
    controls["QUERY_ONLY"] = query_only(research)
    print(json.dumps(controls, sort_keys=True, indent=2))
