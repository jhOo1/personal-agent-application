"""Conditional one-draw reference and permutation check on identical delivered pools."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import sys

from repeated_choice import choose
from repeated_choice_replay import replay


def summarize(pools, scores):
    distribution = Counter({0: 1})
    selected = Counter()
    by_order = [Counter() for _ in range(6)]
    patterns = Counter()
    guide = [{"use_instruction":"brief"}]  # Force the same comparison inside either cue stratum.
    for uid, answers in pools.items():
        grades = [scores[uid, i] for i in range(3)]
        if not all(grades):
            continue
        passed = [int(s["task_completeness"] == 5 and s["aar_numerator"] == s["aar_denominator"]
                      and s["mr_numerator"] == 0) for s in grades]
        patterns[sum(passed)] += 1
        picks = choose(guide, answers)
        for name, i in picks.items():
            selected[name] += passed[i]
        for totals, order in zip(by_order, permutations(range(3))):
            picks = choose(guide, [answers[i] for i in order])
            for name, i in picks.items():
                totals[name] += passed[order[i]]
        updated = Counter()
        for n, ways in distribution.items():
            for verdict in passed:
                updated[n+verdict] += ways
        distribution = updated
    assignments = sum(distribution.values())
    assert assignments == 3**sum(patterns.values())
    return dict(complete_scored_pools=sum(patterns.values()), delivered_pools=len(pools),
                per_task_pass_count_histogram=patterns, observed=selected, by_order=by_order,
                achievable_joint_max=sum(n for k,n in patterns.items() if k),
                uniform_expected=sum(n*w for n,w in distribution.items())/assignments,
                one_draw_schedules=assignments,
                schedules_at_least_selected=sum(w for n,w in distribution.items() if n>=selected["shortest"]),
                distribution=distribution)


def stratify(pools, scores):
    return {name: summarize({uid: a for uid, (flag, a) in pools.items() if flag == cue}, scores)
            for cue, name in ((True, "brevity_cue"), (False, "cue_absent_control"))}


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]), stratify), sort_keys=True, indent=2))
