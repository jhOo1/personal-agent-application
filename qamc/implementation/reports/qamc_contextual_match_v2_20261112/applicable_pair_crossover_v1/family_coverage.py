"""Count complete-history coverage per donor using existing crossed scores."""
from collections import defaultdict
from itertools import permutations
import json
from pathlib import Path


def summarize(pairs):
    families = defaultdict(dict)
    for pair in pairs:
        left, right = map(tuple, pair["histories"])
        matrix = families[pair["family"]]
        for donor, target, grade in zip((right,left), (left,right), pair["directions"], strict=True):
            key = (donor,target)
            assert key not in matrix
            values = grade["scores"]
            assert all(type(v) is int and 0 <= v <= grade["positions"] for v in values.values())
            matrix[key] = all(values[t] == grade["positions"] for t in ("DetailedJudge","Figure14Judge"))
    out = []
    for matrix in families.values():
        histories = {target for _,target in matrix}
        assert set(matrix) == set(permutations(histories, 2))
        # The diagonal passed on both templates by the original enrollment rule.
        coverage = [1 + sum(matrix[donor,t] for t in histories if t != donor) for donor in sorted(histories)]
        out.append(dict(histories=len(histories), donor_coverage=coverage, best=max(coverage)))
    return out


if __name__ == "__main__":
    results = json.loads(Path(__file__).with_name("RESULTS.json").read_text())
    print(json.dumps(summarize(results["pairs"]),indent=2))
