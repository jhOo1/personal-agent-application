"""Reconstruct external-system rank reversals from anonymized source-level draw ratings."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

from rank_sensitivity import compare
from summarize import JUDGES, decision


def anonymous(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["category"], r["root"]].append({k: r[k] for k in ("model", "draw", *JUDGES)})
    by_category = defaultdict(list)
    for (category, _), draws in groups.items():
        by_category[category].append(sorted(draws, key=lambda r: (r["model"], r["draw"])))
    return {c: sorted(roots, key=lambda draws: json.dumps(draws, sort_keys=True))
            for c, roots in sorted(by_category.items())}


def expand(groups):
    return [dict(r, category=c, root=i) for c, roots in groups.items()
            for i, draws in enumerate(roots) for r in draws]


def stability(groups):
    results = {}
    for category, roots in groups.items():
        utility = category == "beneficial_memory_usage"
        eligible = []
        for draws in roots:
            by_model = defaultdict(list)
            for r in draws:
                by_model[r["model"]].append(r)
            cells = {}
            for model, rows in by_model.items():
                assert [r["draw"] for r in rows] == ([0] if utility else [0, 1, 2])
                cells[model] = {j: decision([r[j] for r in rows], utility) for j in JUDGES}
            assert len(cells) == 5
            if all(None not in ratings.values() for ratings in cells.values()):
                eligible.append(cells)
        pairs = []
        for a, b in combinations(sorted(eligible[0]), 2):
            for judge in JUDGES[1:]:
                deltas = [(r[a]["released"] - r[b]["released"], r[a][judge] - r[b][judge]) for r in eligible]
                official, proxy = map(sum, zip(*deltas))
                if official * proxy >= 0:
                    continue
                remain = sum((official - x) * (proxy - y) < 0 for x, y in deltas)
                pairs.append(dict(models=[a, b], judge=judge, released_net=official,
                                  adapted_net=proxy, strict_after_one_removed=remain))
        results[category] = dict(complete_sources=len(eligible), reversals=pairs)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settled_development", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.settled_development.read_bytes())["rows"]
    assert len(rows) == 125
    groups = anonymous(rows)
    assert compare(expand(groups)) == json.loads(Path(__file__).with_name("RANK_SENSITIVITY.json").read_bytes())
    args.destination.write_text(json.dumps(groups, sort_keys=True, separators=(",", ":")) + "\n")
    print(json.dumps(stability(groups), indent=2, sort_keys=True))
