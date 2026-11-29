"""Paired deployment outcomes, retaining unknowns at draw, root and pair level."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("breadth", "surface", "memgate", "direct", "anchored")
GRADERS = ("GPT", "Qwen")
BU = "beneficial_memory_usage"


def root_status(rows, grader):
    ratings = [r[grader] for r in rows]
    utility = rows[0]["track"] == BU
    assert len(ratings) == (1 if utility else 3)
    if any((v != 3 if utility else v >= 3) for v in ratings if v is not None):
        return "F"
    return "?" if None in ratings else "P"


def paired_category(test, control):
    if "?" in (test, control):
        return "unresolved"
    if test == control:
        return "tie"
    return "win" if test == "P" else "loss"


def compare(data):
    groups = defaultdict(list)
    for row in data["rows"]:
        groups[row["source"], row["track"], row["arm"]].append(row)
    sources = sorted({(s,t) for s,t,_ in groups})
    assert len(sources) == 14 and len(data["rows"]) == 140
    out = {}
    for candidate, control in combinations(ARMS, 2):
        notes, counts = [], defaultdict(Counter)
        for s, track in sources:
            a, b = groups[s,track,candidate], groups[s,track,control]
            same_wire = a[0]["wire"] == b[0]["wire"] and a[0]["wire"] is not None
            assert len(set(r["wire"] for r in a)) == len(set(r["wire"] for r in b)) == 1
            if same_wire:
                assert [[r[j] for j in GRADERS] for r in a] == [[r[j] for j in GRADERS] for r in b]
            detail = {"source":s, "track":track, "same_wire":same_wire}
            for j in GRADERS:
                states = (root_status(a,j), root_status(b,j))
                detail[j] = states
                counts[f"{track}/{j}"][paired_category(*states)] += 1
            notes.append(detail)
        out[candidate + "_vs_" + control] = {"same_input":sum(r["same_wire"] for r in notes), "counts":counts, "roots":notes}
    return out


if __name__ == "__main__":
    print(json.dumps(compare(json.loads((HERE/"RESULTS.json").read_bytes())), indent=2))
