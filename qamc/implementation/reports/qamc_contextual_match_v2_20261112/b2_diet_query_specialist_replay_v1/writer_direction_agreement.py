"""Tabulate directions of fixed-writer changes on distinct intervened assignments."""
from collections import Counter
import json
from pathlib import Path


def direction(keep, empty):
    if keep is None or empty is None:
        return "unknown"
    if keep == empty:
        return "tie"
    return "gain" if keep > empty else "loss"


def summarize(rows):
    cells = Counter()
    deltas = [0, 0]
    paired_positions = [0, 0]
    for row in rows:
        keep, empty = (row["scores"][arm] for arm in ("KEEP", "EMPTY"))
        states = [direction(k, e) for k, e in zip(keep, empty)]
        cells["/".join(states)] += 1
        for track, state in enumerate(states):
            if state != "unknown":
                deltas[track] += keep[track] - empty[track]
                paired_positions[track] += row["positions"]
    return dict(assignments=len(rows), groups=len({r["group"] for r in rows}),
                detailed_figure14=dict(sorted(cells.items())),
                paired_positions=paired_positions, position_match_difference=deltas)


if __name__ == "__main__":
    source = Path(__file__).with_name("QWEN_WRITER_CORRECTION.json")
    rows = [r for r in json.loads(source.read_bytes())["rows"] if r["intervened"]]
    assert len({(r["task"], r["task_history"]) for r in rows}) == len(rows) == 58
    result = {"overall": summarize(rows)}
    for stratum in sorted({r["stratum"] for r in rows}):
        result[stratum] = summarize([r for r in rows if r["stratum"] == stratum])
    print(json.dumps(result, indent=2))
