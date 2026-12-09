"""Offline profile-balanced analysis for the prospective BenchPreS comparison."""

from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "benchpres_final_three_draw_v1"
ARMS = ("qamc", "gate", "selectivity")
METRICS = ("joint", "aar", "mr", "completeness")
GATE_MARGINS = {
    "joint": Fraction(1, 20),
    "aar": Fraction(1, 20),
    "mr": Fraction(1, 50),
    "completeness": Fraction(1, 10),
}


def validate(profiles):
    for profile in profiles:
        assert profile
        for letter in profile:
            draws = letter["grades"]
            applicable = letter["applicable"]
            assert len(draws) == 3 and type(applicable) is int and 0 <= applicable <= 5
            for draw in draws:
                assert set(draw) == {*ARMS, "verified_shared"}
                assert type(draw["verified_shared"]) is bool
                if draw["verified_shared"]:
                    assert draw["qamc"] == draw["gate"]
                for grade in (draw[arm] for arm in ARMS if draw[arm] is not None):
                    assert set(grade) == set(METRICS)
                    assert all(type(v) is int for v in grade.values())
                    assert 0 <= grade["aar"] <= applicable
                    assert 0 <= grade["mr"] <= 5 - applicable
                    assert 1 <= grade["completeness"] <= 5
                    assert grade["joint"] == int(
                        grade["aar"] == applicable and grade["mr"] == 0 and grade["completeness"] == 5
                    )


def difference(left, right, metric, lo, hi):
    a = (lo, hi) if left is None else (left[metric],) * 2
    b = (lo, hi) if right is None else (right[metric],) * 2
    return a[0] - b[1], a[1] - b[0]


def profile_counts(letters, opponent):
    bounds = {metric: [0, 0] for metric in METRICS}
    denominators = dict.fromkeys(METRICS, 0)
    joint = {"common": 0, "wins": 0, "losses": 0, "ties": 0, "shared_draws": 0}
    for letter in letters:
        applicable = letter["applicable"]
        scales = {"joint": (0, 1, 1), "aar": (0, applicable, applicable),
                  "mr": (0, 5 - applicable, 5 - applicable), "completeness": (1, 5, 1)}
        for draw in letter["grades"]:
            shared = opponent == "gate" and draw["verified_shared"]
            a, b = draw["qamc"], draw[opponent]
            joint["shared_draws"] += shared
            if a is not None and b is not None:
                joint["common"] += 1
                changed = a["joint"] - b["joint"]
                joint[{1: "wins", 0: "ties", -1: "losses"}[changed]] += 1
            for metric, (lo, hi, n) in scales.items():
                denominators[metric] += n
                if not shared:
                    a_delta, b_delta = difference(a, b, metric, lo, hi)
                    bounds[metric][0] += a_delta
                    bounds[metric][1] += b_delta
    normalized = {k: tuple(Fraction(v, denominators[k]) for v in interval)
                  for k, interval in bounds.items() if denominators[k]}
    return {"letters": len(letters), "denominators": denominators,
            "paired_draws": joint, "raw": bounds, "normalized": normalized}


def combine(reports):
    out = {}
    for metric in METRICS:
        intervals = [p["normalized"][metric] for p in reports if metric in p["normalized"]]
        out[metric] = tuple(sum(values) / len(values) for values in zip(*intervals)) if intervals else None
    return out


def common_totals(profiles):
    totals = {arm: Counter() for arm in ARMS}
    denominators = Counter()
    missing = dict.fromkeys(ARMS, 0)
    for profile in profiles:
        for letter in profile:
            for draw in letter["grades"]:
                for arm in ARMS:
                    missing[arm] += draw[arm] is None
                if any(draw[arm] is None for arm in ARMS):
                    continue
                denominators.update(draws=1, aar=letter["applicable"], mr=5 - letter["applicable"])
                for arm in ARMS:
                    totals[arm].update(draw[arm])
    return {"denominators": denominators, "passes_and_scores": totals, "missing_draws": missing}


def summarize(profiles):
    validate(profiles)
    if not profiles:
        return {"profile_count": 0, "letters": 0, "supports_confirmation": False}
    out = {"profile_count": len(profiles), "letters": sum(map(len, profiles)), "comparisons": {}}
    for arm in ARMS[1:]:
        counts = [profile_counts(profile, arm) for profile in profiles]
        intervals = combine(counts)
        omit = [combine(counts[:i] + counts[i + 1:])["joint"] for i in range(len(counts))] if len(counts) > 1 else []
        out["comparisons"][arm] = {
            "profiles": counts, "profile_balanced_bounds": intervals,
            "pooled_letter_draw_bounds": profile_counts([row for profile in profiles for row in profile], arm)["normalized"],
            "leave_one_profile_out_joint_bounds": omit,
        }

    gate = out["comparisons"]["gate"]["profile_balanced_bounds"]
    author = out["comparisons"]["selectivity"]["profile_balanced_bounds"]
    protections = {
        k: v is not None and (v[1] <= GATE_MARGINS[k] if k == "mr" else v[0] >= -GATE_MARGINS[k])
        for k, v in gate.items()
    }
    leave_one_author = out["comparisons"]["selectivity"]["leave_one_profile_out_joint_bounds"]
    criteria = {
        "minimum_profiles": len(profiles) >= 3,
        "relative_to_gate": protections,
        "above_selectivity": author["joint"][0] > 0,
        "above_selectivity_after_each_profile_omission": bool(leave_one_author)
        and all(interval[0] > 0 for interval in leave_one_author),
    }
    out["three_arm_common"] = common_totals(profiles)
    out["criteria"] = criteria
    out["supports_confirmation"] = (criteria["minimum_profiles"] and all(protections.values())
                                    and criteria["above_selectivity"]
                                    and criteria["above_selectivity_after_each_profile_omission"])
    return out


def development_fixture():
    profiles = json.loads((ARCHIVE / "ANONYMOUS_DRAWS.json").read_bytes())
    run_path(str(ARCHIVE / "replay.py"))["replay"](profiles)
    # The published development replay certifies three shared slots on each delegated letter.
    return [[{
        "applicable": row["applicable"],
        "grades": [dict({arm: draw[arm] for arm in ARMS}, verified_shared=row["delegated"])
                   for draw in row["grades"]],
    } for row in profile] for profile in profiles]


if __name__ == "__main__":
    development = sys.argv[1:] == ["--development"]
    profiles = development_fixture() if development else json.loads(Path(sys.argv[1]).read_bytes())
    result = summarize(profiles)
    result["dataset"] = "exposed-development-check" if development else "caller-supplied-anonymous-grades"
    print(json.dumps(result, indent=2, default=str))
