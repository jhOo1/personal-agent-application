"""Compare the deployed and withdrawal writers on their direct development intersection."""
from collections import Counter
import json
from pathlib import Path
import sys

from summarize import HERE, metrics, read


def reasons(score):
    applied, appropriate, misuses, _, completeness, _ = score
    return tuple(name for name, failed in (
        ("applicable", applied < appropriate), ("misuse", misuses > 0),
        ("completeness", completeness < 5)
    ) if failed)


def matched(rows, method):
    selected = [row for row in rows if row["method"] == method]
    result = {row["uid"]: row for row in selected}
    assert len(result) == len(selected)
    return result


def compare(repo):
    withdrawals = matched(read(repo / "runs" / HERE.parent.name / HERE.name /
                               "private/SETTLED.json")["rows"], "WITHDRAW")
    specialists = matched(read(repo / "reports" / HERE.parent.name /
                               "paper_baseline_validation_156_v1/RESULT_ROWS.json"), "GEPA_SELECTED_BOUNDS")
    transitions, failures, missing = Counter(), Counter(), Counter()
    direct_rows = read(repo / "runs" / HERE.parent.name / "letter_direct_brevity_v1/private/SETTLED.json")["rows"]
    direct = {r["uid"]: r for r in direct_rows}
    assert len(direct) == len(direct_rows) and direct.keys() <= withdrawals.keys()
    joint_misses = Counter()
    shared_preferences, shared_profiles, direct_outcomes = set(), set(), Counter()
    for uid, row in withdrawals.items():
        left, right = specialists.get(uid), row
        a = metrics(left) if left else None
        b = metrics(right)
        if a is None or b is None:
            missing["specialist" if b else ("withdrawal" if a else "both")] += 1
            continue
        def labels(r):
            return {d["preference"]: (d["appropriate"], d["label"]) for d in r["score"]["decisions"]}
        x, y = labels(left), labels(right)
        assert {k: v[0] for k, v in x.items()} == {k: v[0] for k, v in y.items()}
        transitions[f"{a[-1]}{b[-1]}"] += 1
        if a[-1] != b[-1]:
            loser, score = ("withdrawal", b) if a[-1] else ("specialist", a)
            failures[loser + "/" + "+".join(reasons(score))] += 1
        if not a[-1] and not b[-1]:
            missed = {k for k, (ok, label) in x.items()
                      if ok and label == "do_not_follow" and y[k][1] == label}
            joint_misses[str(len(missed))] += 1
            shared_preferences.update(missed)
            shared_profiles.add(right["group"])
            d = direct.get(uid)
            direct_score = metrics(d) if d else None
            if direct_score:
                assert labels(d).keys() == x.keys()
            direct_outcomes["untriggered" if d is None else
                            ("invalid" if direct_score is None else
                             ("passed" if direct_score[-1] else "failed"))] += 1
    assert sum(transitions.values()) + sum(missing.values()) == len(withdrawals)
    return dict(assigned=len(withdrawals), common=sum(transitions.values()),
                specialist_then_withdrawal=dict(transitions), missing=dict(missing),
                discordant_failure_conditions=dict(failures),
                distinct_common_missed_preferences=len(shared_preferences),
                profiles_with_common_failure=len(shared_profiles), direct_writer_on_common_failures=dict(direct_outcomes),
                common_failures_by_number_of_identical_applicable_misses=dict(joint_misses))


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1])), indent=2, sort_keys=True))
