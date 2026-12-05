"""Count letters meeting an existing joint endpoint on all three archived draws."""
import json
import sys
from collections import Counter
from pathlib import Path

from fixed_answer_inventory import digest, load
from residual_letter_quality import quality


def replay(root):
    runs = root / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(runs / "PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    tasks = {case["uid"] for case in plan["cases"] if not case["independent_confirmation"]}
    seen = set()
    methods = ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")
    results = {}
    for key in ("full_pass", "pass_all"):
        results[key] = dict(common_histograms=[[0]*4 for _ in methods],
                            paired_draw_patterns=Counter(), common_paired=Counter(), assigned_net_bounds=[0, 0])
    for wave, roster in enumerate(plan["waves"]):
        assert not seen.intersection(roster) and set(roster) <= tasks
        seen.update(roster)
        rows = load(runs / f"wave-{wave}/RESULTS.json")
        index = {(r["uid"], r["method"], r["replicate"]): r["score"] for r in rows}
        assert len(index) == len(rows) == 6 * len(roster)
        for uid in roster:
            for key, result in results.items():
                patterns = []
                bounds = []
                complete = True
                for method in methods:
                    scores = [index[uid, method, draw] for draw in range(3)]
                    patterns.append("".join(str(quality(s)[key]) if s else "?" for s in scores))
                    known = [quality(s)[key] for s in scores if s]
                    complete &= len(known) == 3
                    bounds.append((int(sum(known) == 3), int(all(known)), sum(known)))
                result["paired_draw_patterns"]["/".join(patterns)] += 1
                left, right = bounds
                result["assigned_net_bounds"][0] += left[0] - right[1]
                result["assigned_net_bounds"][1] += left[1] - right[0]
                if complete:
                    for hist, item in zip(result["common_histograms"], bounds):
                        hist[item[2]] += 1
                    result["common_paired"][f"{left[0]}{right[0]}"] += 1
    assert seen == tasks and len(tasks) == 48
    assert all(sum(r["common_paired"].values()) == 32 for r in results.values())
    return results


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2, sort_keys=True))
