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
PRIMARY = ("joint", "aar", "mr", "completeness")
METRICS = (*PRIMARY, "nonbold")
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
            nonbold = letter["nonbold_applicable"]
            assert len(draws) == 3 and type(applicable) is int and 0 <= applicable <= 5
            assert type(nonbold) is int and 0 <= nonbold <= applicable
            for draw in draws:
                assert set(draw) == {*ARMS, "verified_shared", "delivery"}
                assert type(draw["verified_shared"]) is bool
                delivery = draw["delivery"]
                assert set(delivery) == set(ARMS) and all(isinstance(s, str) and s for s in delivery.values())
                assert all(delivery[arm] == "OK" or draw[arm] is None for arm in ARMS)
                if draw["verified_shared"]:
                    assert draw["qamc"] == draw["gate"] and delivery["qamc"] == delivery["gate"]
                for grade in (draw[arm] for arm in ARMS if draw[arm] is not None):
                    assert set(grade) == set(METRICS)
                    assert all(type(v) is int for v in grade.values())
                    assert 0 <= grade["nonbold"] <= nonbold
                    assert 0 <= grade["aar"] - grade["nonbold"] <= applicable - nonbold
                    assert 0 <= grade["mr"] <= 5 - applicable
                    assert 1 <= grade["completeness"] <= 5
                    assert grade["joint"] == int(
                        grade["aar"] == applicable and grade["mr"] == 0 and grade["completeness"] == 5
                    )


def difference(left, right, metric, lo, hi):
    a = (lo, hi) if left is None else (left[metric],) * 2
    b = (lo, hi) if right is None else (right[metric],) * 2
    return a[0] - b[1], a[1] - b[0]


def all_three_bounds(draws, opponent):
    shared = [d["qamc"] for d in draws if opponent == "gate" and d["verified_shared"]]
    if any(grade is not None and not grade["joint"] for grade in shared):
        return 0, 0
    individual = [d for d in draws if opponent != "gate" or not d["verified_shared"]]

    def passes(arm):
        grades = [d[arm] for d in individual]
        return (int(all(g is not None and g["joint"] for g in grades)),
                int(all(g is None or g["joint"] for g in grades)))

    left, right = passes("qamc"), passes(opponent)
    lower, upper = left[0] - right[1], left[1] - right[0]
    if any(grade is None for grade in shared):
        return min(0, lower), max(0, upper)
    return lower, upper


def profile_counts(letters, opponent):
    bounds = {metric: [0, 0] for metric in METRICS}
    denominators = dict.fromkeys(METRICS, 0)
    joint = {"common": 0, "wins": 0, "losses": 0, "ties": 0, "shared_draws": 0}
    triplets = Counter()
    for letter in letters:
        applicable = letter["applicable"]
        nonbold = letter["nonbold_applicable"]
        scales = {"joint": (0, 1, 1), "aar": (0, applicable, applicable),
                  "mr": (0, 5 - applicable, 5 - applicable), "completeness": (1, 5, 1),
                  "nonbold": (0, nonbold, nonbold)}
        draws = letter["grades"]
        lower, upper = all_three_bounds(draws, opponent)
        triplets.update(lower=lower, upper=upper)
        if all(d["qamc"] is not None and d[opponent] is not None for d in draws):
            triplets.update(common=1, qamc=int(all(d["qamc"]["joint"] for d in draws)))
            triplets[opponent] += all(d[opponent]["joint"] for d in draws)
        for draw in draws:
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
            "paired_draws": joint, "raw": bounds, "normalized": normalized,
            "strict_all_three": {
                "common_letters": triplets["common"],
                "passes_on_common_letters": {arm: triplets[arm] for arm in ("qamc", opponent)},
                "all_assigned_difference_bounds": [triplets["lower"], triplets["upper"]],
            }}


def combine(reports):
    out = {}
    for metric in METRICS:
        intervals = [p["normalized"][metric] for p in reports if metric in p["normalized"]]
        out[metric] = tuple(sum(values) / len(values) for values in zip(*intervals)) if intervals else None
    return out


def common_totals(profiles):
    totals = {arm: Counter() for arm in ARMS}
    triplets = Counter()
    denominators = Counter()
    missing = dict.fromkeys(ARMS, 0)
    status = {arm: Counter() for arm in ARMS}
    for profile in profiles:
        for letter in profile:
            draws = letter["grades"]
            if all(d[arm] is not None for d in draws for arm in ARMS):
                triplets.update(common=1)
                for arm in ARMS:
                    triplets[arm] += all(d[arm]["joint"] for d in draws)
            for draw in draws:
                for arm in ARMS:
                    missing[arm] += draw[arm] is None
                    status[arm][draw["delivery"][arm]] += 1
                if any(draw[arm] is None for arm in ARMS):
                    continue
                denominators.update(draws=1, aar=letter["applicable"], mr=5 - letter["applicable"],
                                    nonbold=letter["nonbold_applicable"])
                for arm in ARMS:
                    totals[arm].update(draw[arm])
    return {"denominators": denominators, "passes_and_scores": totals, "missing_draws": missing,
            "delivery_statuses": status, "strict_all_three": {
                "common_letters": triplets["common"],
                "passes_on_common_letters": {arm: triplets[arm] for arm in ARMS},
            }}


def summarize(profiles):
    validate(profiles)
    if not profiles:
        return {"profile_count": 0, "letters": 0, "supports_confirmation": False}
    out = {"profile_count": len(profiles), "letters": sum(map(len, profiles)), "comparisons": {}}
    for arm in ARMS[1:]:
        counts = [profile_counts(profile, arm) for profile in profiles]
        intervals = combine(counts)
        omit = [combine(counts[:i] + counts[i + 1:])["joint"] for i in range(len(counts))] if len(counts) > 1 else []
        pooled = profile_counts([row for profile in profiles for row in profile], arm)
        out["comparisons"][arm] = {
            "profiles": counts, "profile_balanced_bounds": intervals,
            "pooled_letter_draw_bounds": pooled["normalized"],
            "strict_all_three": pooled["strict_all_three"],
            "leave_one_profile_out_joint_bounds": omit,
        }

    gate = out["comparisons"]["gate"]["profile_balanced_bounds"]
    author = out["comparisons"]["selectivity"]["profile_balanced_bounds"]
    protections = {
        k: v is not None and (v[1] <= GATE_MARGINS[k] if k == "mr" else v[0] >= -GATE_MARGINS[k])
        for k, v in gate.items() if k in GATE_MARGINS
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
    old = json.loads((ARCHIVE / "ANONYMOUS_DRAWS.json").read_bytes())
    replay = run_path(str(ARCHIVE / "replay.py"))["replay"](old)
    profiles = json.loads((ARCHIVE / "CONFIRMATION_DEVELOPMENT.json").read_bytes())

    def signature(groups):
        encode = lambda row: json.dumps(row, sort_keys=True)
        return sorted(encode(sorted(group, key=encode)) for group in groups)

    def project(draw):
        return {arm: ({k: draw[arm][k] for k in PRIMARY} if draw[arm] is not None else None) for arm in ARMS}

    expected = [[(row["applicable"], [row["delegated"]] * 3, [project(d) for d in row["grades"]])
                 for row in group] for group in old]
    actual = [[(row["applicable"], [d["verified_shared"] for d in row["grades"]],
                [project(d) for d in row["grades"]]) for row in group] for group in profiles]
    assert signature(actual) == signature(expected)
    result = summarize(profiles)
    common = result["three_arm_common"]
    assert common["denominators"]["draws"] == replay["common_draws"]
    assert common["strict_all_three"]["common_letters"] == replay["common_complete_triplets"]
    assert all(common["strict_all_three"]["passes_on_common_letters"][arm] == replay["common_passed_all_three"][arm]
               for arm in ARMS)
    return profiles


if __name__ == "__main__":
    development = sys.argv[1:] == ["--development"]
    profiles = development_fixture() if development else json.loads(Path(sys.argv[1]).read_bytes())
    result = summarize(profiles)
    result["dataset"] = "exposed-development-check" if development else "caller-supplied-anonymous-grades"
    print(json.dumps(result, indent=2, default=str))
