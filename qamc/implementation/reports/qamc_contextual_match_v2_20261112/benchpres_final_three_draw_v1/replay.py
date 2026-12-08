"""Recompute leader, delivery, and missingness comparisons from anonymous draws."""

from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("before", "qamc", "gate", "selectivity")
METRICS = ("joint", "aar", "mr", "completeness")


def validate(letter):
    applicable = letter["applicable"]
    draws = letter["grades"]
    rendered = letter["rendered"]
    assert type(applicable) is int and 0 <= applicable <= 5 and len(draws) == 3
    assert type(letter["delegated"]) is bool and len(rendered) == len(set(rendered))
    assert set(rendered) <= set(range(3)) and not (letter["delegated"] and rendered)
    for index, row in enumerate(draws):
        assert set(row) == set(ARMS)
        if letter["delegated"]:
            assert row["qamc"] == row["before"] == row["gate"]
        if index in rendered:
            assert row["before"] and row["qamc"] and row["qamc"] != row["before"]
        else:
            assert row["qamc"] == row["before"]
        for grade in row.values():
            if grade is None:
                continue
            assert set(grade) == set(METRICS) and all(type(value) is int for value in grade.values())
            assert 0 <= grade["aar"] <= applicable and 0 <= grade["mr"] <= 5 - applicable
            assert 1 <= grade["completeness"] <= 5
            assert grade["joint"] == int(grade["aar"] == applicable and grade["mr"] == 0
                                          and grade["completeness"] == 5)


def joint_bounds(cells):
    return int(all(cell and cell["joint"] for cell in cells)), int(all(cell is None or cell["joint"] for cell in cells))


def margins(letters, comparator):
    bounds = defaultdict(Counter)
    joint_counts = Counter()
    shared_letters = 0
    for letter in letters:
        left = [row["qamc"] for row in letter["grades"]]
        right = [row[comparator] for row in letter["grades"]]
        if None not in left + right:
            joint_counts.update(common_letters=1, qamc=int(all(r["joint"] for r in left)),
                                opponent=int(all(r["joint"] for r in right)))
        if letter["delegated"] and comparator == "gate":
            shared_letters += 1
            continue
        lower, upper = joint_bounds(left)
        other_lower, other_upper = joint_bounds(right)
        bounds["joint_all_three"].update(lower=lower-other_upper, upper=upper-other_lower)
        size = letter["applicable"]
        limits = {"joint": (0, 1), "aar": (0, size), "mr": (0, 5-size), "completeness": (1, 5)}
        for first, second in zip(left, right, strict=True):
            for metric, (low, high) in limits.items():
                bounds[metric].update(lower=(first[metric] if first is not None else low)
                                           - (second[metric] if second is not None else high),
                                      upper=(first[metric] if first is not None else high)
                                           - (second[metric] if second is not None else low))
    return {"all_assigned_difference_bounds": bounds, "complete_letter_all_three": joint_counts,
            "shared_gate_letters": shared_letters}


def by_correspondence_path(profiles):
    paths = {"delegated": defaultdict(Counter), "compiled": defaultdict(Counter)}
    for profile in profiles:
        for name, counts in paths.items():
            letters = [letter for letter in profile if letter["delegated"] == (name == "delegated")]
            if not letters:
                continue
            for opponent in ("gate", "selectivity"):
                block = counts[opponent]
                block.update(profiles=1, letters=len(letters), assigned_draws=3 * len(letters))
                for letter in letters:
                    for row in letter["grades"]:
                        before, final, control = (row[key] for key in ("before", "qamc", opponent))
                        if final is None or control is None:
                            continue
                        assert before is not None
                        block.update(common_draws=1, before=before["joint"], qamc=final["joint"],
                                     opponent=control["joint"], wins=int(final["joint"] > control["joint"]),
                                     losses=int(final["joint"] < control["joint"]))
    return paths


def replay(profiles):
    assigned = [row for profile in profiles for row in profile]
    assert profiles and all(profiles) and assigned
    for letter in assigned:
        validate(letter)
    common = {arm: Counter() for arm in ARMS}
    per_draw = [{"count": 0, "applicable": 0, "inappropriate": 0,
                 "aar": Counter(), "mr": Counter(), "joint": Counter()} for _ in range(3)]
    drop_profiles = []
    full_triplets = {arm: 0 for arm in ARMS}
    active_letters, complete, attached, common_edits = 0, 0, 0, 0
    for profile in profiles:
        profile_delta = Counter()
        for letter in profile:
            eligible = [all(row.values()) for row in letter["grades"]]
            active_letters += any(eligible)
            complete += all(eligible)
            if all(eligible):
                for arm in ARMS:
                    full_triplets[arm] += all(row[arm]["joint"] for row in letter["grades"])
            attached += len(letter["rendered"])
            for index, row in enumerate(letter["grades"]):
                if not eligible[index]:
                    continue
                common_edits += index in letter["rendered"]
                draw = per_draw[index]
                draw["count"] += 1
                draw["applicable"] += letter["applicable"]
                draw["inappropriate"] += 5 - letter["applicable"]
                for arm, grade in row.items():
                    common[arm].update(grade)
                    for metric in ("aar", "mr", "joint"):
                        draw[metric].update({arm: grade[metric]})
                profile_delta.update({arm: row["qamc"]["joint"] - row[arm]["joint"]
                                      for arm in ("gate", "selectivity")})
        drop_profiles.append(profile_delta)

    means = {arm: {metric: str(sum(Fraction(d[metric][arm], d[denom])
                                    for d in per_draw) / 3) if all(d[denom] for d in per_draw) else None
                   for metric, denom in (("aar", "applicable"), ("mr", "inappropriate"))}
             for arm in ARMS}
    omission = {arm: sorted(common["qamc"]["joint"] - common[arm]["joint"] - g[arm] for g in drop_profiles)
                for arm in ("gate", "selectivity")}
    return {"issued": 0, "profiles": len(profiles), "letters": len(assigned), "assigned_draws": len(assigned) * 3,
            "rendered_draws": attached, "rendered_common_draws": common_edits, "common_letters": active_letters,
            "common_draws": sum(d["count"] for d in per_draw), "common_per_draw": per_draw, "common": common,
            "common_complete_triplets": complete, "common_passed_all_three": full_triplets,
            "mean_draw_rates": means, "common_leave_one_profile_out": omission,
            "pairwise": {arm: margins(assigned, arm) for arm in ("gate", "selectivity")},
            "by_correspondence_path": by_correspondence_path(profiles)}


if __name__ == "__main__":
    rows = json.loads((HERE / "ANONYMOUS_DRAWS.json").read_bytes())
    print(json.dumps(replay(rows), indent=2, sort_keys=True))
