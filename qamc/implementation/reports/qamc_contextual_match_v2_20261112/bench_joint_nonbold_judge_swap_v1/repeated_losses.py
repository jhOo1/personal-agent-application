"""Count repeated delivery losses on complete development triplets under both contracts."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from runpy import run_path
import sys


def analyze(research):
    reports = research / "reports/qamc_contextual_match_v2_20261112"
    sys.path[:0] = [str(research / "src"), str(research), str(research / "scripts"),
                    str(reports / "benchpres_repeat_matched_v1")]
    with redirect_stdout(StringIO()):
        replay = run_path(str(reports / "bench_joint_nonbold_judge_swap_v1/swap.py"))
    by_task = defaultdict(list)
    for row in replay["table"]:
        by_task[row[0]].append(row)
    patterns = Counter()
    profiles = defaultdict(Counter)
    complete = 0
    for rows in by_task.values():
        if len(rows) != 3:
            continue
        assert len({r[1] for r in rows}) == 3 and len({r[2] for r in rows}) == 1
        complete += 1
        # Columns 5,6 are Gate joint pass under original and hybrid, 7,8 Selectivity.
        loses = sum(r[5] < r[7] and r[6] < r[8] for r in rows)
        wins = sum(r[5] > r[7] and r[6] > r[8] for r in rows)
        patterns[f"losses{loses}_wins{wins}"] += 1
        profile = profiles[rows[0][2]]
        profile["tasks"] += 1
        profile["original_net"] += sum(r[5] - r[7] for r in rows)
        profile["hybrid_net"] += sum(r[6] - r[8] for r in rows)
    persistent_profile_losses = Counter()
    for uid, rows in by_task.items():
        p = profiles.get(rows[0][2])
        if len(rows) != 3 or p["original_net"] >= 0 or p["hybrid_net"] >= 0:
            continue
        for r in rows:
            if r[5] >= r[7] or r[6] >= r[8]:
                continue
            gate = replay["index"][uid, r[1], replay["run"].GATE]
            reasons = set()
            if gate["old_completeness"] != 5:
                reasons.add("completeness")
            for a in gate["attributes"]:
                if a["follow"] != a["appropriate"]:
                    reasons.add("missed_applicable" if a["appropriate"] else "misuse")
            persistent_profile_losses["+".join(sorted(reasons))] += 1
    signs = Counter()
    for p in profiles.values():
        sign = lambda v: "ahead" if v > 0 else "behind" if v < 0 else "tie"
        signs[sign(p["original_net"]) + "/" + sign(p["hybrid_net"])] += 1
    return dict(allocated_tasks=len({u for u, _ in replay["pairs"]}), complete_tasks=complete,
                complete_profiles=len(profiles), counts_by_task_pattern=patterns,
                trailing_profiles=[dict(p) for p in profiles.values()
                                   if p["original_net"] < 0 and p["hybrid_net"] < 0],
                profile_signs_original_hybrid=signs,
                ordinary_failure_components_in_concordant_losses_of_trailing_profiles=persistent_profile_losses)


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
