"""Measure when previously generated KEEP/EMPTY endpoints reward different within-task choices."""
from collections import defaultdict
import json
from pathlib import Path


def summarize(rows, track):
    groups = defaultdict(list)
    for row in rows:
        groups[row["task"]].append(tuple(row["scores"][arm][track] for arm in ("EMPTY", "KEEP")))
    empty = keep = per_task = per_history = conflict = 0
    for endpoints in groups.values():
        left, right = map(sum, zip(*endpoints))
        empty += left
        keep += right
        per_task += max(left, right)
        per_history += sum(max(a,b) for a,b in endpoints)
        conflict += any(a>b for a,b in endpoints) and any(a<b for a,b in endpoints)
    return dict(assignments=len(rows), positions=sum(r["positions"] for r in rows),
                task_groups=len(groups), repeated_task_groups=sum(len(v)>1 for v in groups.values()),
                opposing_directions=conflict, empty=empty, keep=keep,
                task_oracle=per_task, history_oracle=per_history)


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    rows = json.loads((base / "b2_diet_query_specialist_replay_v1/QWEN_WRITER_CORRECTION.json").read_bytes())["rows"]
    enrolled = [r for r in rows if r["intervened"]]
    paired = [r for r in enrolled if None not in r["scores"]["EMPTY"] + r["scores"]["KEEP"]]
    signs = defaultdict(lambda: [set(), set()])
    for row in paired:
        for t, (empty, keep) in enumerate(zip(row["scores"]["EMPTY"], row["scores"]["KEEP"])):
            signs[row["task"]][t].add((keep > empty) - (keep < empty))
    both = sum(all({-1, 1} <= s for s in tracks) for tracks in signs.values())
    print(json.dumps(dict(enrolled=len(enrolled), groups_opposing_on_both_tracks=both, detailed=summarize(paired,0),
                          figure14=summarize(paired,1)), indent=2))
