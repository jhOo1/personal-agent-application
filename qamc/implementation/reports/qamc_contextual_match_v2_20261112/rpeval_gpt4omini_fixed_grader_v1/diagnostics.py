"""Compare the exact-wire GPT-4o-mini receipts with the other two graders."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
MINI = run_path(str(HERE / "trial.py"))
TRIAL, PAIRED = MINI["TRIAL"], MINI["PAIRED"]
READ, ARMS, METRICS = MINI["READ"], MINI["ARMS"], MINI["METRICS"]
FIGURE, STAGE = MINI["FIGURE"], MINI["STAGE"]


def selection_report(cards, scores):
    strata = {}
    for label, ignore in (("all_ignore", True), ("any_applicable", False)):
        rows = {uid: card for uid, card in cards.items() if (card["stratum"] == "all_A") == ignore}
        panel = TRIAL["compare"](rows, scores)
        strata[label] = {
            "assigned_tasks": len(rows), "assigned_positions": sum(c["positions"] for c in rows.values()),
            "common_metrics": panel["fieldwise"], "missing": panel["missing"],
            "nonzero_underuse": {a: sum((scores[uid][a]["UPB"] or 0) > 0 for uid in rows) for a in ARMS},
            "nonzero_feasibility_errors": {a: sum((scores[uid][a]["LF"] or 0) > 0 for uid in rows) for a in ARMS},
            "known_underuse_while_full_match": {
                a: sum((scores[uid][a]["UPB"] or 0) > 0 and scores[uid][a]["Macro"] == 1 for uid in rows) for a in ARMS
            },
        }
    return strata


def leave_one(cards, graders):
    by_metric = {}
    for metric in METRICS:
        active = [uid for uid in cards if all(scores[uid][arm][metric] is not None
                                               for scores in graders.values() for arm in ARMS)]
        if len(active) < 2:
            by_metric[metric] = {"common_sources": len(active), "contrasts": {}}
            continue
        sign = 1 if metric in ("Micro", "Macro") else -1
        comparisons = {}
        for arm in ARMS[1:]:
            signs = Counter()
            estimates = {}
            all_deltas = [[sign * (scores[uid]["QAMC"][metric] - scores[uid][arm][metric])
                           for uid in active] for scores in graders.values()]
            for label, values in zip(graders, all_deltas, strict=True):
                total = sum(values)
                estimates[label] = {"full": total, "omit_one_source": [total - max(values), total - min(values)]}
            for values in zip(*all_deltas, strict=True):
                signs.update(["".join(PAIRED["sign"](v) for v in values)])
            comparisons[arm] = {"estimates": estimates, "direction_counts": dict(sorted(signs.items()))}
        by_metric[metric] = {"common_sources": len(active), "contrasts": comparisons}
    return by_metric


def report(research):
    cards, _, qwen, gpt = PAIRED["reconstruct"](research)
    root = research / "runs" / HERE.parent.name
    private = root / HERE.name / "private"
    pin = READ(private / "FROZEN.json")
    manifest = READ(private / f"{STAGE}_manifest.json")["units"]
    archive = READ(private / f"{STAGE}_archive.json")
    units = {(r["unit"]["root_id"], r["unit"]["method"]): r for r in manifest}
    original = {(r["unit"]["root_id"], r["unit"]["method"]): r["request"]
                for r in READ(root / "rpeval_generative_quality_regrade_v1/private/GPTFigure14_manifest.json")["units"]}
    assert len(original) == 136
    scores = {uid: {} for uid in cards}
    for (uid, method), wire in original.items():
        wire = dict(wire, model=MINI["MODEL"])
        digest = TRIAL["sha"](wire)
        if digest in archive:
            path = root / archive[digest]
        else:
            row = units[uid, method]
            assert row["request"] == wire
            path = private / STAGE / "visible" / TRIAL["sampling_key"](row["unit"]) / "record.json"
        archive_row = TRIAL["read_receipt"](path, wire, pin["service"])
        scores[uid][method] = TRIAL["validated"](archive_row["doc"], FIGURE, cards[uid]["positions"])
    settled = READ(private / "SETTLED_AGGREGATE.json")["views"]["exact_wire"]
    assert TRIAL["compare"](cards, scores) == settled["mini_figure14"]
    return {"sources": len(cards), "new_model_calls": 0, "strata": selection_report(cards, scores),
            "paired_source_sensitivity": leave_one(cards, {"Qwen": qwen, "GPT-4.1": gpt, "GPT-4o-mini": scores})}


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
