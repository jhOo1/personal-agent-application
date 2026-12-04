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
    transitions = Counter()
    transition_groups = {}
    deltas = [0, 0]
    paired_positions = [0, 0]
    for row in rows:
        keep, empty = (row["scores"][arm] for arm in ("KEEP", "EMPTY"))
        def full_pass(grades):
            if any(v != row["positions"] for v in grades if v is not None):
                return "fail"
            return "unknown" if None in grades else "pass"

        transition = full_pass(empty) + "/" + full_pass(keep)
        transitions[transition] += 1
        transition_groups.setdefault(transition, set()).add(row["group"])
        states = [direction(k, e) for k, e in zip(keep, empty)]
        cells["/".join(states)] += 1
        for track, state in enumerate(states):
            if state != "unknown":
                deltas[track] += keep[track] - empty[track]
                paired_positions[track] += row["positions"]
    return dict(assignments=len(rows), groups=len({r["group"] for r in rows}),
                empty_to_keep_two_template_pass=dict(sorted(transitions.items())),
                groups_per_transition={k: len(v) for k, v in sorted(transition_groups.items())},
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
