"""Within-question allocation of one-call revisions. Python 3.10+, offline."""
from collections import defaultdict
import json
from pathlib import Path
from random import Random


def report(rows):
    groups = defaultdict(list)
    for question, selected, base, after in rows:
        if not (type(question) is int and selected in (None,0,1) and base in (0,1) and
                (after in (0,1) if selected is not None else after is None)):
            raise ValueError("Invalid observation")
        groups[question].append((selected, base, after))
    if len(groups) != 40 or any(len(block) != 6 for block in groups.values()):
        raise ValueError("Expected 40 questions with six profiles each")
    n0 = sum(row[2] for row in rows)
    result = {"initial": n0}
    for label, codes in [("second_D", [1]), ("second_I",[0]), ("all", [0,1])]:
        changes = [a-b for q, s, b, a in rows if s in codes]
        result[label] = dict(calls=len(changes), gains=changes.count(1), losses=changes.count(-1),
                             net=sum(changes), correct=n0+sum(changes))
    if [result[a]["calls"] for a in ("second_D","second_I","all")] != [20,88,108]:
        raise ValueError("Unexpected total")
    # Uniform selection without replacement at the observed budget for each question.
    gaps = []
    overlap = 0
    for q in sorted(groups):
        candidates = [(s, a-b) for s, b, a in groups[q] if s is not None]
        k = sum(s for s, _ in candidates)
        overlap += 0 < k < len(candidates)
        expected = k*sum(diff for _, diff in candidates)/len(candidates) if k else 0.0
        gaps.append(sum(s*diff for s,diff in candidates) - expected)
    rng = Random(20261216)
    draws = sorted(100*sum(rng.choices(gaps,k=40))/240 for _ in range(10000))
    result.update(mixed_questions=overlap,
                  uniform_expected_net=round(result["second_D"]["net"]-sum(gaps),4),
                  gap_pp=round(100*sum(gaps)/240,4),
                  ci95=[round(draws[i],2) for i in (250,9750)])
    return result


if __name__ == "__main__":
    print(json.dumps(report(json.loads(Path(__file__).with_name("selection.json").read_bytes())),indent=2))
