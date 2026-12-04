"""Compare both observed directions of answer reuse over the same enrolled pairs."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent


def compare():
    helpers = run_path(str(HERE/"all_pair_transfer.py"))
    forward = {}
    helpers["analyze"](forward)
    scores = {(r["task"], r["task_history"]): r for r in
              helpers["rows"]("QWEN_WRITER_CORRECTION.json")["rows"]}
    reverse = helpers["rows"]("ALL_PAIR_REVERSE.json")["pairs"]
    assert len(reverse) == len(forward) == 86
    seen = set()
    initial_gains = {(r["task"], r["ignore"], r["applicable"]) for r in
                     helpers["rows"]("GAIN_TRANSFER_RESULTS.json")["rows"]}
    assert len(initial_gains) == 15
    completion = {(r["task"], r["ignore"], r["applicable"]): r for r in
                  helpers["rows"]("ALL_PAIR_COMPLETION.json")["rows"]}
    remaining_witnesses = Counter()
    partition = defaultdict(list)
    matrix = Counter()
    by_group = defaultdict(list)
    endpoints = {side: Counter() for side in ('ignore', 'applicable')}
    gaps = Counter()
    both_own = Counter()
    both_own_groups = set()
    destinations = Counter()
    reverse_positions = Counter()
    for r in reverse:
        k = (r["task"], r["ignore"], r["applicable"])
        assert k not in seen and k in forward
        seen.add(k)
        for side, counts in endpoints.items():
            counts[r["task"], r[side]] += 1
        a, b = (scores[k[0], j] for j in k[1:])
        own = helpers["verdict"](a["scores"]["KEEP"], a["positions"])
        assert own == r["ignore_own"] and a["group"] == b["group"] == r["group"]
        if r["identity_verified"]:
            assert len(r["crossed"]) == 2
            crossed = helpers["verdict"](r["crossed"], b["positions"])
        else:
            assert r["crossed"] is None
            crossed = "unknown"
        states = (own, crossed)
        back = "fail" if "fail" in states else "unknown" if "unknown" in states else "pass"
        assert back == r["reverse_shared"]
        gaps[b["positions"] - a["positions"]] += 1
        applicable_own = helpers["verdict"](b["scores"]["KEEP"], b["positions"])
        if own == applicable_own == "pass":
            both_own[forward[k], back] += 1
            both_own_groups.add(r["group"])
            destinations.update(ignore=a["positions"], applicable=b["positions"])
            assert r["identity_verified"] and None not in r["crossed"]
            reverse_positions.update(Detailed=r["crossed"][0], Figure14=r["crossed"][1])
        if k not in initial_gains and forward[k] == "pass":
            record = completion[k]
            assert record["verdict"] == "pass"
            remaining_witnesses[record["origin"], back] += 1
        partition["initial_gain" if k in initial_gains else "remaining"].append((forward[k], back))
        matrix[forward[k], back] += 1
        by_group[r["group"]].append((forward[k], back))

    def bounds(pairs):
        low = sum((f == "pass") - (b != "fail") for f, b in pairs)
        high = sum((f != "fail") - (b == "pass") for f, b in pairs)
        return [low, high]

    pairs = [p for values in by_group.values() for p in values]
    omit = [bounds([p for g, values in by_group.items() if g != group for p in values]) for group in by_group]
    group_ranges = [bounds(values) for values in by_group.values()]
    group_signs = Counter(
        "positive" if low > 0 else "negative" if high < 0 else
        "zero" if low == high == 0 else "unresolved"
        for low, high in group_ranges
    )
    equal_group_bounds = [
        sum(rng[i] / len(values) for rng, values in zip(group_ranges, by_group.values())) / len(by_group)
        for i in (0, 1)
    ]
    return dict(remaining_forward_witness_origin_and_reverse={
                    origin+"/"+back: n for (origin, back), n in sorted(remaining_witnesses.items())},
                initial_gain_partition={
                    name: dict(pairs=len(group), difference_bounds=bounds(group),
                               cells={f+"/"+b: n for (f,b),n in sorted(Counter(group).items())})
                    for name, group in partition.items()},
                endpoint_pair_multiplicities={
                    side: {str(k): n for k, n in sorted(Counter(counts.values()).items())}
                    for side, counts in endpoints.items()},
                equal_group_rate_difference_bounds=equal_group_bounds,
                group_direction_counts=dict(group_signs),
                pairs=len(pairs), source_groups=len(by_group),
                forward_reverse={f+"/"+b: n for (f,b),n in sorted(matrix.items())},
                applicable_minus_ignore_position_counts={str(k): v for k,v in sorted(gaps.items())},
                both_own_pass=dict(pairs=sum(both_own.values()), groups=len(both_own_groups),
                                   directions={f+"/"+b: n for (f,b),n in sorted(both_own.items())},
                                   destination_positions=dict(destinations),
                                   ignore_answer_matches_on_applicable=dict(reverse_positions)),
                reverse_totals=dict(Counter(b for _,b in pairs)),
                difference_bounds=bounds(pairs),
                omit_one_group_bounds=[min(v[0] for v in omit), max(v[1] for v in omit)])


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
