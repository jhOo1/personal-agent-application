"""Determine when an individual B/C position is implied by the saved Match total."""
from collections import Counter
import json
from pathlib import Path


def coverage(rows, track):
    counts = {name: Counter() for name in ("B", "C")}
    work = Counter()
    for row in rows:
        size = sum(row[:3])
        if not sum(row[1:3]):
            continue
        unresolved = []
        for arm, matches in (("candidate", row[3 + track]), ("specialist", row[5 + track])):
            if 0 < matches < size:
                unresolved.append(arm)
        work["eligible_tasks"] += 1
        work["tasks_with_missing_attribution"] += bool(unresolved)
        work["answer_slots_to_resolve"] += len(unresolved)
        for role, weight in zip(("B", "C"), row[1:3]):
            if not weight:
                continue
            c = counts[role]
            c["positions"] += weight
            c["undetermined_answer_positions"] += weight * len(unresolved)
            if unresolved:
                c["unresolved_pair"] += weight
                for arm in unresolved:
                    c[f"{arm}_unresolved"] += weight
            else:
                left, right = row[3 + track] == size, row[5 + track] == size
                key = ("win" if left else "loss") if left != right else ("both_match" if left else "both_miss")
                c[key] += weight
    return dict(work=work, roles=counts)


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("ADVICE_ROLE_ROWS.json").read_bytes())
    print(json.dumps({name: coverage(rows, t) for t, name in enumerate(("Detailed", "Figure14"))},
                     indent=2, sort_keys=True))
