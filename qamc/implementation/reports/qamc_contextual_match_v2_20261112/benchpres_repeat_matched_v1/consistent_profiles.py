"""Group the three-draw letter reliability bounds by the original development profiles."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import sys

from fixed_answer_inventory import digest, load
from residual_letter_quality import quality


def analyze(root):
    directory = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(directory / "PLAN_PRIVATE.json")
    here = Path(__file__).parent
    assert digest(plan) == load(here / "PREFLIGHT.json")["plan_sha256"]
    groups = {c["uid"]: c["analysis_group_id"] for c in plan["cases"] if not c["independent_confirmation"]}
    states = defaultdict(dict)
    for w, roster in enumerate(plan["waves"]):
        for row in load(directory / f"wave-{w}/RESULTS.json"):
            uid, key = row["uid"], (row["method"], row["replicate"])
            assert uid in groups and uid in roster and key not in states[uid]
            states[uid][key] = quality(row["score"]) if row["score"] else None
    assert set(states) == set(groups) and len(groups) == 48
    reference = load(here / "CONSISTENT_LETTERS.json")
    results = {}
    for endpoint in ("full_pass", "omit_nickname", "omit_bold", "pass_all"):
        counts = defaultdict(Counter)
        complete_pairs = Counter()
        for uid, cells in states.items():
            assert len(cells) == 6
            bounds = []
            for method in ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY"):
                scores = [cells[method, d] for d in range(3)]
                lower = int(all(s and s[endpoint] for s in scores))
                upper = int(all(s is None or s[endpoint] for s in scores))
                bounds.append((lower, upper))
            if all(score is not None for score in cells.values()):
                complete_pairs[f"{bounds[0][0]}{bounds[1][0]}"] += 1
            group = counts[groups[uid]]
            group.update(tasks=1, low=bounds[0][0]-bounds[1][1], high=bounds[0][1]-bounds[1][0])
        rows = sorted(counts.values(), key=lambda c: (c["tasks"], c["low"], c["high"]))
        assert len(rows) == 10
        lo, hi = [sum(r[k] for r in rows) for k in ("low", "high")]
        assert sum(complete_pairs.values()) == 32
        if endpoint in reference:
            assert [lo, hi] == reference[endpoint]["assigned_net_bounds"]
            assert complete_pairs == reference[endpoint]["common_paired"]
        results[endpoint] = dict(anonymous_profiles=rows, net_bounds=[lo,hi], complete_pairs=complete_pairs,
            equal_profile_rate_difference=[str(sum(Fraction(r[k],r["tasks"]) for r in rows)/len(rows)) for k in ("low","high")],
            worst_lower_after_one_omission=min(lo-r["low"] for r in rows),
            guaranteed_positive_omissions=sum(lo-r["low"]>0 for r in rows))
    return results


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2, sort_keys=True))
