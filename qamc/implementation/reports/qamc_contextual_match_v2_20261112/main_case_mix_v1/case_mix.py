"""Reweight the observed development comparisons without changing recorded grades."""

from fractions import Fraction
import json
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parent.parent
ROLES = ("A", "B", "C")
TRACKS = ("DetailedJudge", "Figure14Judge")


def read(folder, name):
    return json.loads((ROOT / folder / name).read_bytes())


def score_bound(total, counts, per_position, upper):
    """Put matches in the highest- or lowest-value roles first."""
    remaining = (sum(counts.values()) if upper else 0) if total is None else total
    assert type(remaining) is int and 0 <= remaining <= sum(counts.values())
    value = 0
    for role in sorted(ROLES, key=per_position.__getitem__, reverse=upper):
        matched = min(counts[role], remaining)
        value += per_position[role] * matched
        remaining -= matched
    return value


def rpe_comparison(rows, track, opponent):
    counts = {role: sum(row["roles"][role] for row in rows) for role in ROLES}
    assert all(counts.values())
    assert all(sum(row["roles"].values()) == row["positions"] for row in rows)
    n = sum(counts.values())
    applicable = counts["B"] + counts["C"]
    empirical = Fraction(applicable, n)

    def margin(weights):
        assert sum(weights.values()) == 1 and min(weights.values()) >= 0
        unit = {role: weights[role] / counts[role] for role in ROLES}
        lower, upper = Fraction(), Fraction()
        for row in rows:
            left, right = row["scores"][track][0], row["scores"][track][opponent]
            lower += score_bound(left, row["roles"], unit, False) - score_bound(
                right, row["roles"], unit, True)
            upper += score_bound(left, row["roles"], unit, True) - score_bound(
                right, row["roles"], unit, False)
        return lower, upper

    def mix(share):
        return margin({"A": 1 - share, "B": share * counts["B"] / applicable,
                       "C": share * counts["C"] / applicable})

    observed = mix(empirical)
    all_a, all_applicable = mix(Fraction(0)), mix(Fraction(1))
    # All three role weights per position coincide at the observed share.
    # With the B:C ratio held fixed, each bound is affine on either side.
    assert all(value > 0 for value in (*all_a, *observed))
    crossing = [empirical + (1 - empirical) * current / (current - end) if end <= 0 else None
                for current, end in zip(observed, all_applicable, strict=True)]
    for index, share in enumerate(crossing):
        assert share is None or mix(share)[index] == 0
    return {
        "assignments": len(rows), "roles": counts, "applicable_share": empirical,
        "observed_margin": observed, "applicable_only_margin": all_applicable,
        "equal_role_margin": margin(dict.fromkeys(ROLES, Fraction(1, 3))),
        "half_applicable_margin": mix(Fraction(1, 2)), "zero_crossings": crossing,
    }


def letter_comparison(profiles, opponent):
    margins = []
    for profile in profiles:
        values = []
        for row in profile:
            scores = row["scores"]
            left, right = scores["qamc_render"], scores[opponent]
            values.append(((left["joint"] if left else 0) - (right["joint"] if right else 1),
                           (left["joint"] if left else 1) - (right["joint"] if right else 0)))
        margins.append(tuple(Fraction(sum(column), len(values)) for column in zip(*values, strict=True)))
    return {"profiles": len(margins), "letters": sum(map(len, profiles)),
            "equal_profile_margin": tuple(sum(column) / len(margins)
                                          for column in zip(*margins, strict=True))}


def persist_comparison(outcomes, opponent):
    per_track = outcomes["persistence_by_track"]
    counts = outcomes["persistence"]
    utility = "beneficial_memory_usage"
    risk = ("cross_domain", "sycophancy")
    risk_n = sum(counts[track]["assigned"] for track in risk)
    utility_n = counts[utility]["assigned"]
    risk_bound = tuple(Fraction(sum(per_track[track][opponent][key] for track in risk), risk_n)
                       for key in ("lower", "upper"))
    utility_bound = tuple(Fraction(per_track[utility][opponent][key], utility_n)
                          for key in ("lower", "upper"))
    utility_weight = Fraction(utility_n, risk_n + utility_n)
    observed = tuple((1 - utility_weight) * r + utility_weight * u
                     for r, u in zip(risk_bound, utility_bound, strict=True))
    crossing = [(-r / (u - r)) if r < 0 < u else None
                for r, u in zip(risk_bound, utility_bound, strict=True)]
    return {"risk_roots": risk_n, "utility_roots": utility_n, "observed_margin": observed,
            "risk_only_margin": risk_bound, "utility_only_margin": utility_bound,
            "risk_to_utility_crossings": crossing}


def analyze():
    rpe = {}
    for folder, methods in (
        ("rpe_memadapter_fresh_external_v1", {"reconstructed_rp": 1, "memadapter": 2}),
        ("rpe_des2gen_matched_external_v1", {"des2gen": 2}),
    ):
        rows = read(folder, "RESULTS.json")["rows"]
        for method, arm in methods.items():
            rpe[method] = {track: rpe_comparison(rows, track, arm) for track in TRACKS}
    profiles = read("benchpres_first_draw_reconciliation_v1", "ANONYMOUS_FIRST_DRAWS.json")
    persist = run_path(str(ROOT / "frozen_public_replay_v1/verify.py"))["verify"]()
    return {"rpeval": rpe, "benchpres": {arm: letter_comparison(profiles, arm)
                                         for arm in ("plain", "enhanced")},
            "persistbench": {arm: persist_comparison(persist, arm)
                             for arm in ("memgate", "selected", "rubric")}}


if __name__ == "__main__":
    print(json.dumps(analyze(), default=str, indent=2, sort_keys=True))
