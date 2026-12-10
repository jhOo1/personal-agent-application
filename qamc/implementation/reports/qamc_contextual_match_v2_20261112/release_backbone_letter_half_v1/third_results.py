"""Export and replay matched GPT-4.1 scores for the 200-task expansion."""
import argparse
from collections import Counter
import json
from pathlib import Path

from settle import HERE, NAMES, QUALITY, RPE, digest, read, rpe_table


def export(research):
    private = research / "runs" / HERE.parent.name / HERE.name / "private"
    catalog_file = research / "reports" / HERE.parent.name / "native_full_coverage_catalog_v1/CURRENT.json"
    cards = {r["uid"]: r for r in read(catalog_file)["rows"]}
    roster = read(HERE / "RPE_THIRD_ROSTER.json")
    uids = read(private / "rpe_expansion.json")["uids"]
    assigned = {(track, i) for track, group in roster.items() for i in group}
    assert len(uids) == 200 and {(cards[u]["track"], cards[u]["row_index"]) for u in uids} == assigned
    rows = []
    for uid in uids:
        scores = {
            arm: read(private / "scores" / (digest([uid, arm, 0]) + ".json"))["scores"]
            for arm in RPE
        }
        rows.append({"track": cards[uid]["track"], "positions": cards[uid]["memory_count"], "scores": scores})
    path = HERE / "RPE_THIRD_SCORES.json"
    path.write_text(json.dumps(sorted(rows, key=digest), sort_keys=True, separators=(",", ":")) + "\n")


def render(rows):
    assert len(rows) == 200 and sorted(Counter(r["track"] for r in rows).values()) == [50]*4
    assert all(set(r["scores"]) == set(RPE) for r in rows)
    result = rpe_table(rows, RPE)
    lines = [
        "# Five GPT-4.1 methods on the stratified 200-task RPEval sample", "",
        "All five methods use the same task roster and the fixed Qwen3.8-Flash judge. QAMC and RP use their existing GPT-4.1 outputs. Each metric includes the tasks with a valid score for every method. Severity ranges from 0 to 5, with lower scores preferred. [Sampling amendment](RPE_THIRD_SCOPE.md)", "",
        "| Measure | Paired tasks | " + " | ".join(NAMES[a] for a in RPE) + " |",
        "| --- | ---: | " + " | ".join("---:" for a in RPE) + " |",
    ]
    for field in QUALITY:
        cell = result[field]
        n = cell["den"]
        values = []
        for a in RPE:
            total = cell["totals"][a]
            values.append(("unavailable" if not n else
                           f"{total}/{n} ({100*total/n:.1f}%)" if field in ("Micro", "Macro")
                           else f"{total/n:.2f}"))
        lines.append("| " + " | ".join([field, str(cell["paired"]), *values]) + " |")
    lines += ["", "Valid accuracy scores out of 200 assignments per method:", ""]
    lines += [f"- {NAMES[a]}: {result['Macro']['coverage'][a]['tasks']}/200." for a in RPE]
    lines += ["", "The separate [GPT-4.1 QAMC and RP release comparison](GPT_PAIR.md) covers all 600 assigned tasks. [Anonymous scores](RPE_THIRD_SCORES.json)", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    if args.export:
        export(args.export)
    summary = render(read(HERE / "RPE_THIRD_SCORES.json"))
    path = HERE / "RPE_THIRD.md"
    if args.export:
        path.write_text(summary)
    assert path.read_text() == summary
    print("Verified GPT-4.1 five-method results for the 200 allocated tasks.")
