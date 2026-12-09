"""Reconstruct four-cell outcomes from the archived fixed-writer exposure study."""
from collections import Counter, defaultdict
from itertools import product
import json

from all_pair_transfer import rows, verdict
from withdrawal_witness_sources import key
from withdrawal_shared import compare


def completions(value):
    return ("pass", "fail") if value == "unknown" else (value,)


def measure(cohort):
    coverage = Counter()
    exposure = Counter()
    discovery = Counter()
    reversals = [0, 0]
    for row in cohort:
        keep_own, empty_own = row["own"]
        keep_cross, empty_cross = row["cross"]
        if "unknown" not in (keep_own, empty_own, keep_cross, empty_cross):
            coverage["complete_pairs"] += 1
        coverage["keep_ignore_known"] += keep_cross != "unknown"
        coverage["empty_ignore_known"] += empty_cross != "unknown"
        exposure[f"{keep_own}/{empty_own}"] += 1
        if (keep_own, empty_own) == ("pass", "fail"):
            discovery[keep_cross] += 1
        if not row["intervened"]:
            # The two arms used the identical delivery under both histories.
            continue
        possible = {
            (k1, e1, k0, e0) in (("pass", "fail", "fail", "pass"), ("fail", "pass", "pass", "fail"))
            for k1, e1, k0, e0 in product(*(completions(s) for s in (*row["own"], *row["cross"])))
        }
        reversals[0] += possible == {True}
        reversals[1] += True in possible
    return {
        "pairs": len(cohort),
        "source_groups": len({row["group"] for row in cohort}),
        "coverage": {name: coverage[name] for name in
                     ("complete_pairs", "keep_ignore_known", "empty_ignore_known")},
        "own_keep_empty": dict(exposure),
        "keep_ignore_among_own_keep_wins": dict(discovery),
        "strict_reversals_bounds": reversals,
    }


def summarize():
    pair_states = {}
    compare(pair_states)
    histories = {(r["task"], r["task_history"]): r for r in rows("QWEN_WRITER_CORRECTION.json")["rows"]}
    assigned = {key(r): r for r in rows("ALL_PAIR_FIXED_CONTROLS.json")["pairs"]}
    discoveries = {key(r): r for r in rows("GAIN_TRANSFER_RESULTS.json")["rows"]}
    keep_completion = {key(r): r for r in rows("ALL_PAIR_COMPLETION.json")["rows"]}
    empty_completion = rows("EMPTY_TRANSFER_COMPLETION.json")
    empty_target = key(empty_completion["pair"])
    groups = {r["group"] for r in discoveries.values()}
    assert assigned.keys() == pair_states.keys() and empty_target in assigned

    partitions = defaultdict(list)
    for k, shared in pair_states.items():
        task, ignore_id, applicable_id = k
        ignore, applicable = histories[task, ignore_id], histories[task, applicable_id]
        own = tuple(verdict(applicable["scores"][arm], applicable["positions"]) for arm in ("KEEP", "EMPTY"))
        keep_cross = "unknown"
        if k in discoveries:
            grade = discoveries[k]
            assert grade["positions"] == ignore["positions"]
            keep_cross = verdict(grade["crossed_grades"], ignore["positions"])
        elif k in keep_completion:
            grade = keep_completion[k]
            if grade["origin"] == "identical_fixed_path":
                # The archived named control uses the same text. Both own-history grades passed.
                assert own == ("pass", "pass") and not applicable["intervened"]
                keep_cross = assigned[k]["FIGURE17_EMPTY"]
            elif "crossed" in grade:
                assert grade["ignore_positions"] == ignore["positions"]
                keep_cross = verdict(grade["crossed"].values(), ignore["positions"])

        empty_cross = "unknown" if applicable["intervened"] else keep_cross
        if k == empty_target:
            assert applicable["intervened"] and empty_completion["positions"] == ignore["positions"]
            empty_cross = verdict(empty_completion["grades"].values(), ignore["positions"])

        cross = (keep_cross, empty_cross)
        known_shared = tuple("fail" if "fail" in cells else "unknown" if "unknown" in cells else "pass"
                             for cells in zip(own, cross))
        assert known_shared == shared
        group = assigned[k]["group"]
        assert group == applicable["group"] == ignore["group"]
        row = dict(group=group, own=own, cross=cross, intervened=applicable["intervened"])
        partition = "discovery" if k in discoveries else "same_sources" if group in groups else "other_sources"
        partitions[partition].append(row)
        partitions["all"].append(row)
    return {partition: measure(cohort) for partition, cohort in partitions.items()}


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
