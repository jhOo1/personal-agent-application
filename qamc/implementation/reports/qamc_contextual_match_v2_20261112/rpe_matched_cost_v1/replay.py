"""Aggregate observed generation cost and two-track Match on the same tasks."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
METHODS = ("QAMC", "RP", "MEMADAPTER")


def replay(rows):
    totals = {method: Counter() for method in METHODS}
    pairwise = {}
    for row in rows:
        assert type(row["positions"]) is int and row["positions"] > 0
        assert len(row["costs"]) == len(METHODS) and len(row["matches"]) == 2
        for costs in row["costs"]:
            assert set(costs) == {"calls", "tokens"} and all(type(v) is int and v > 0 for v in costs.values())
        for scores in row["matches"]:
            assert len(scores) == len(METHODS)
            assert all(type(v) is int and 0 <= v <= row["positions"] for v in scores)
        for index, method in enumerate(METHODS):
            totals[method].update(row["costs"][index])
            totals[method].update(detailed=row["matches"][0][index], figure14=row["matches"][1][index])
    for index, control in enumerate(METHODS[1:], 1):
        paired = Counter()
        token_changes = []
        for row in rows:
            qamc, opponent = row["costs"][0], row["costs"][index]
            token_delta = qamc["tokens"] - opponent["tokens"]
            call_delta = qamc["calls"] - opponent["calls"]
            score_deltas = [track[0] - track[index] for track in row["matches"]]
            token_changes.append(token_delta)
            paired.update(
                fewer_tokens=int(token_delta < 0), more_tokens=int(token_delta > 0),
                fewer_calls=int(call_delta < 0), more_calls=int(call_delta > 0),
                fewer_tokens_no_match_loss=int(token_delta < 0 and min(score_deltas) >= 0),
                fewer_tokens_and_dual_match_gain=int(token_delta < 0 and min(score_deltas) > 0),
                any_match_loss=int(min(score_deltas) < 0),
                dual_match_gain=int(min(score_deltas) > 0),
            )
        difference = totals["QAMC"]["tokens"] - totals[control]["tokens"]
        pairwise[control] = dict(paired, token_difference=difference, median_token_difference=median(token_changes),
                                 percent_token_difference=round(100 * difference / totals[control]["tokens"], 1))
    return dict(tasks=len(rows), positions=sum(row["positions"] for row in rows), totals=totals, pairwise=pairwise)


if __name__ == "__main__":
    print(json.dumps(replay(json.loads((HERE / "ANONYMOUS_COSTS.json").read_bytes())), indent=2, sort_keys=True))
