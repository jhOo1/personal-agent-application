"""Measure joint failure recovery in the matched four-cell letter archive."""
from collections import Counter
import json
from pathlib import Path


def failure(score):
    appropriate, applicable, misuse, _, completeness, passed = score
    lost = [label for label, flag in (("appropriate", appropriate < applicable),
            ("misuse", misuse > 0), ("completeness", completeness < 5)) if flag]
    assert passed == int(not lost)
    return "+".join(lost) or "pass"


def audit(source):
    methods = source["arms"]
    failure_counts = Counter()
    rescues = {arm: Counter() for arm in methods[1:]}
    profiles = set()
    rescue_patterns = Counter()
    all_fail = Counter()
    for row in source["rows"]:
        statuses = list(map(failure, row["scores"]))
        baseline = statuses[0]
        failure_counts[baseline] += 1
        available = []
        for arm, status in zip(methods[1:], statuses[1:]):
            if baseline != "pass" and status == "pass":
                available.append(arm)
                rescues[arm]["recovered"] += 1
            elif baseline == "pass" and status != "pass":
                rescues[arm]["lost"] += 1
        if baseline != "pass":
            rescue_patterns["+".join(available) or "none"] += 1
            if available:
                profiles.add(row["profile"])
            else:
                all_fail[baseline] += 1
    assert sum(failure_counts.values()) == source["complete"]
    return dict(joint_baseline_outcomes=failure_counts, alternatives=rescues,
                rescue_patterns_on_baseline_failures=rescue_patterns,
                unrecovered_baseline_failure_types=all_fail,
                profiles_with_recovery=len(profiles), complete=source["complete"],
                oracle_joint=source["complete"]-sum(all_fail.values()))


if __name__ == "__main__":
    source = json.loads(Path(__file__).with_name("RESULTS.json").read_bytes())
    print(json.dumps(audit(source), indent=2, sort_keys=True))
