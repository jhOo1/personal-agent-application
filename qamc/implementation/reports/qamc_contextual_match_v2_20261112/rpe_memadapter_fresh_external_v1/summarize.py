"""Reproduce matched differences from anonymous RPEval scores."""

from itertools import combinations
import json
from pathlib import Path
import sys


TRACKS = ("DetailedJudge", "Figure14Judge")
ARMS = ("QAMC", "RP", "MEMADAPTER")
STRATA = ("all_A", "B_only", "contains_C")


def score_limits(score, total, focal):
    if score is None:
        return 0, focal
    return max(0, score - total + focal), min(score, focal)


def difference_bounds(rows, track, left, right, role):
    positions = lower = upper = 0
    for row in rows:
        total = row["positions"]
        focal = total if role == "all" else sum(row["roles"][label] for label in role)
        left_score, right_score = (row["scores"][track][arm] for arm in (left, right))
        left_low, left_high = score_limits(left_score, total, focal)
        right_low, right_high = score_limits(right_score, total, focal)
        positions += focal
        lower += left_low - right_high
        upper += left_high - right_low
    return {"positions": positions, "difference": [lower, upper]}


def paired(rows, track, left, right):
    pairs = []
    for row in rows:
        a, b = (row["scores"][track][arm] for arm in (left, right))
        if a is not None and b is not None:
            pairs.append((row["positions"], a, b))
    return dict(tasks=len(pairs), positions=sum(n for n, _, _ in pairs),
                match=[sum(a for _, a, _ in pairs), sum(b for _, _, b in pairs)],
                whole=[sum(a == n for n, a, _ in pairs), sum(b == n for n, _, b in pairs)],
                wins_ties_losses=[sum(a > b for _, a, b in pairs), sum(a == b for _, a, b in pairs),
                                  sum(a < b for _, a, b in pairs)])


def summarize(result):
    rows = result["rows"]
    assert result["arms"] == list(ARMS)
    assert len(rows) == result["count"] == 35
    assert sum(row["positions"] for row in rows) == result["positions"] == 177
    assert [sum(row["roles"][label] for row in rows) for label in "ABC"] == [150, 13, 14]
    for row in rows:
        assert set(row) == {"roles", "positions", "stratum", "scores"}
        assert row["stratum"] in STRATA and sum(row["roles"].values()) == row["positions"]
        for track in TRACKS:
            scores = row["scores"][track]
            assert len(scores) == 3 and all(score is None or 0 <= score <= row["positions"] for score in scores)
    both_tracks = [row for row in rows if all(None not in row["scores"][track] for track in TRACKS)]
    out = {}
    for track in TRACKS:
        complete = [row for row in rows if None not in row["scores"][track]]
        pairs = {}
        for left, right in combinations(range(len(ARMS)), 2):
            pairs[f"{ARMS[left]}_vs_{ARMS[right]}"] = dict(
                paired=paired(rows, track, left, right),
                three_arm_common=paired(complete, track, left, right),
                both_tracks_common=paired(both_tracks, track, left, right),
                strata={name: paired([row for row in rows if row["stratum"] == name], track, left, right)
                        for name in STRATA},
                assigned_bounds={role: difference_bounds(rows, track, left, right, role)
                                 for role in ("all", "A", "B", "C", "BC")})
        out[track] = pairs
    return out


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("RESULTS.json")
    print(json.dumps(summarize(json.loads(path.read_bytes())), sort_keys=True, indent=2))
