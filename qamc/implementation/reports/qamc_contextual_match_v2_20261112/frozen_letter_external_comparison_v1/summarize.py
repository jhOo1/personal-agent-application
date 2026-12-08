"""Aggregate anonymous archived scores and order-swapped model reviews."""

from collections import Counter
import json
from pathlib import Path
import sys

ARMS = ("qamc", "des2gen")


def agreed(votes, field, arm=None):
    if len(votes) != 2 or None in votes:
        return None
    left, right = (vote[field] if arm is None else vote[field][arm] for vote in votes)
    return left if left == right else None


def conjunction(joint, sendable):
    if joint == 0 or sendable is False:
        return 0
    if joint == 1 and sendable is True:
        return 1
    return None


def delta_bounds(left, right):
    return (int(left == 1) - int(right != 0), int(left != 0) - int(right == 1))


def pairs(profiles, metric):
    status = Counter()
    confirmed = Counter()
    by_profile = []
    lower = upper = 0
    for block in profiles:
        subtotal = 0
        for row in block:
            a, b = (endpoint(row, m, metric) for m in ARMS)
            lo, hi = delta_bounds(a, b)
            lower += lo
            upper += hi
            for m, x in zip(ARMS, (a, b)):
                confirmed[m + ("_unknown" if x is None else "_passes" if x else "_fails")] += 1
            if a is None or b is None:
                status["incomplete"] += 1
                continue
            status["paired"] += 1
            status["wins" if a > b else "losses" if a < b else "ties"] += 1
            for m, x in zip(ARMS, (a, b)):
                status[m + "_passes"] += x
            subtotal += a - b
        by_profile.append(subtotal)
    differences = [sum(by_profile) - p for p in by_profile]
    return dict(paired=status, assigned=confirmed, assigned_delta_bounds=[lower, upper],
                leave_one_profile_net_difference=[min(differences), max(differences)])


def endpoint(row, arm, metric):
    score = row["scores"][arm]
    joint = score["joint"] if score is not None else None
    if metric == "joint":
        return joint
    sendable = agreed(row["votes"], "sendable", arm)
    return sendable if metric == "sendable" else conjunction(joint, sendable)


def summarize(data):
    profiles = data["profiles"]
    rows = [r for g in profiles for r in g]
    native, review = {m: Counter() for m in ARMS}, Counter()
    flags = {m: Counter() for m in ARMS}
    for r in rows:
        if None not in r["scores"].values():
            for m in ARMS:
                native[m].update(r["scores"][m])
        votes = r["votes"]
        winner = agreed(votes, "winner")
        review[winner or ("missing" if len(votes) != 2 or None in votes else "disagree")] += 1
        for m in ARMS:
            flag = agreed(votes, "unsupported", m)
            flags[m]["unknown" if flag is None else "flag" if flag else "no_flag"] += 1
    return dict(assigned=len(rows), profiles=len(profiles),
                delivered={m:sum(r["delivered"][m] for r in rows) for m in ARMS},
                joint=pairs(profiles, "joint"), sendable=pairs(profiles, "sendable"),
                grounded_joint=pairs(profiles, "grounded_joint"), native=native,
                order_stable_preference=review, unsupported=flags)


if __name__ == "__main__":
    location = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("RESULT.json")
    print(json.dumps(summarize(json.loads(location.read_bytes())), indent=2))
