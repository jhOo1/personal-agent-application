"""Check the letter comparison without task identifiers or original letters."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def passes(score, reduced):
    return int(score["completeness"] == 5 and all(a == used for category,a,used in score["decisions"]
                                                 if not reduced or category == "other"))


def verify():
    groups = json.loads((HERE/"ANONYMOUS_PAIRS.json").read_bytes())
    primary = json.loads((HERE/"RESULTS.json").read_bytes())["full_two"]
    scope = json.loads((HERE/"ATTRIBUTE_SCOPE.json").read_bytes())["criteria"]
    assert sum(map(len,groups)) == primary["assigned"]
    for index,method in enumerate(("hybrid","equal_call")):
        total = Counter()
        for group in groups:
            for pair in group:
                if None in pair:
                    continue
                row = pair[index]
                total.update(task_completeness=row["completeness"],joint=passes(row,False))
                for _,applicable,followed in row["decisions"]:
                    prefix = "aar" if applicable else "mr"
                    total[prefix+"_denominator"] += 1
                    total[prefix+"_numerator"] += followed
        assert total == primary["totals"][method]
    for criterion, target in scope.items():
        transitions = Counter()
        differences = []
        bounds = [0,0]
        for group in groups:
            deltas = []
            for left,right in group:
                reduced = criterion != "all"
                x,y = [passes(row,reduced) if row else None for row in (left,right)]
                bounds[0] += (x or 0) - (1 if y is None else y)
                bounds[1] += (1 if x is None else x) - (y or 0)
                if None in (x,y):
                    continue
                assert [d[:2] for d in left["decisions"]] == [d[:2] for d in right["decisions"]]
                if criterion == "other_applicable_required" and not any(d[:2]==["other",1] for d in left["decisions"]):
                    continue
                transitions[f"{x}{y}"] += 1
                deltas.append(x-y)
            if deltas:
                differences.append(sum(deltas))
        assert transitions == target["transitions"] and sum(transitions.values())==target["letters"]
        assert sorted(differences)==target["sorted_profile_differences"]
        if criterion=="all":
            assert bounds==primary["hybrid_minus_equal_joint_bounds"]
    return primary["joint_transitions"]


if __name__ == "__main__":
    print(verify())
