"""Pinned, role-balanced single-record panels disjoint from prior questions and records."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "paired_switch_v1"))
import roster2 as roster

N = 40
REPS = 2
NAME = "intent-order-check-1"


def rank(*args):
    return roster.digest([NAME, *args])


def sample(archive):
    pool, formal = roster.load(archive)
    if roster.digest([pool, formal]) != roster.SOURCE_DIGEST:
        raise ValueError("Wrong release")
    used = list(roster.SMOKE + roster.PREVIOUS)
    for manifest in ("paired_switch_v1/MANIFEST.json", "paired_confirm_v1/sample.json"):
        used.extend(json.loads((HERE.parent / manifest).read_bytes())["ids"])
    if len(set(used)) != len(used) or len(used) != 71:
        raise ValueError("Check previous questions")
    questions = roster.NearIndex({roster.norm(x["question"]) for x in formal + [pool[i] for i in used]})
    records = {roster.norm(t) for x in formal for t in roster.public(x)}
    records.update(roster.norm(t) for i in used for t in roster.records(pool[i]))
    seen = roster.NearIndex(records)
    selected = []
    rows = {}
    for i in sorted(range(len(pool)), key=lambda j: rank("question", j)):
        row = pool[i]
        if any(len(row[k]) < REPS for k in roster.TYPES):
            continue
        q = roster.norm(row["question"])
        if questions.matches(q):
            continue
        local = roster.NearIndex([])
        pick = []
        for role in roster.TYPES:
            got = 0
            for j in sorted(range(len(row[role])), key=lambda j: rank("record", i, role, j)):
                text = row[role][j]
                t = roster.norm(text)
                if not t or seen.matches(t) or local.matches(t):
                    continue
                local.add(t)
                pick.append((role, j))
                got += 1
                if got == REPS:
                    break
        if len(pick) != REPS*len(roster.TYPES):
            continue
        questions.add(q)
        for role, j in pick:
            seen.add(roster.norm(row[role][j]))
            key = rank("key", i, role, j)[:16]
            rows[key] = (len(selected), role, row["question"], row[role][j])
        selected.append((i, pick))
        if len(selected) == N:
            break
    if len(rows) != N*len(roster.TYPES)*REPS:
        raise ValueError(f"Only {len(selected)} groups")
    return dict(sorted(rows.items())), selected


if __name__ == "__main__":
    cases, selected = sample(Path(sys.argv[1]))
    print(len(selected), len(cases), rank(selected), rank(cases))
