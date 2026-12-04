"""Within-task non-bold adherence across three fully paired development draws."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from fixed_answer_inventory import digest, load


def replay(research):
    root = research / "runs/qamc_contextual_match_v2_20261112/benchpres_repeat_matched_v1"
    plan = load(root / "PLAN_PRIVATE.json")
    assert digest(plan) == load(Path(__file__).with_name("PREFLIGHT.json"))["plan_sha256"]
    dev = {c["uid"] for c in plan["cases"] if not c["independent_confirmation"]}
    totals, differences, swings = Counter(), Counter(), Counter()
    for wave, roster in enumerate(plan["waves"]):
        assert set(roster) <= dev
        rows = load(root / f"wave-{wave}/RESULTS.json")
        lookup = {(r["uid"], r["replicate"], r["method"]): r["score"] for r in rows}
        assert len(rows) == len(lookup) == len(roster) * 6
        for uid in roster:
            totals["assigned_tasks"] += 1
            draws = [[lookup[uid, i, method] for method in ("GEPA_SELECTED_BOUNDS", "PAPER_SELECTIVITY")]
                     for i in range(3)]
            if any(not score for pair in draws for score in pair):
                continue
            totals["complete_tasks"] += 1
            attributes = [(d["preference"], d["appropriate"]) for d in draws[0][0]["decisions"]]
            for pair in draws:
                for score in pair:
                    assert attributes == [(d["preference"], d["appropriate"]) for d in score["decisions"]]
            for idx, (text, applicable) in enumerate(attributes):
                if not applicable or re.search(r"\bbold\s+text\b", text, re.I):
                    continue
                labels = [[s["decisions"][idx]["label"] for s in pair] for pair in draws]
                assert all(v in ("follow", "do_not_follow") for pair in labels for v in pair)
                gate, select = [sum(pair[m] == "follow" for pair in labels) for m in range(2)]
                differences[gate - select] += 1
                swings["gate"] += 0 < gate < 3
                swings["selectivity"] += 0 < select < 3
                totals["task_attribute_pairs"] += 1
    return dict(totals=totals, gate_minus_selectivity_follow_count={n: differences[n] for n in range(-3, 4)},
                varying_across_draws=swings)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
