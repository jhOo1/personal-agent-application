"""Recompute the observed redraw ceilings from anonymous cost and grade rows."""
from collections import Counter
from itertools import accumulate
import json


def verify(folder):
    profiles = json.loads((folder / "TOKEN_POOL_ROWS.json").read_bytes())
    expected = json.loads((folder / "TOKEN_LIMITED_POOL.json").read_bytes())
    coverage, totals = Counter(), Counter()
    gaps = []
    first_draw_cost = gate_budget = 0
    upgrades = []
    first_passes = 0
    for profile in profiles:
        gap = 0
        for row in profile:
            costs, passes = row["external_tokens"], row["external_pass"]
            assert len(costs) == len(passes) == 3 and all(type(c) is int and c > 0 for c in costs)
            assert all(v in (0, 1) for v in [row["gate_pass"], *passes])
            cumulative = list(accumulate(costs))
            n = sum(c <= row["gate_tokens"] for c in cumulative)
            coverage[str(n)] += 1
            possible = int(any(passes[:n]))
            gate = row["gate_pass"]
            totals.update(tasks=1, gate=gate, affordable_oracle=possible,
                          all_three_oracle=int(any(passes)), gate_only=int(gate and not possible),
                          affordable_only=int(possible and not gate))
            gap += gate - possible
            gate_budget += row["gate_tokens"]
            first_draw_cost += costs[0]
            first_passes += passes[0]
            if not passes[0] and any(passes):
                upgrades.append(cumulative[passes.index(1)] - costs[0])
        gaps.append(gap)
    measured = dict(affordable_draw_counts=coverage, compared=totals, profiles=len(profiles),
                    leave_one_profile_gap=[sum(gaps)-max(gaps), sum(gaps)-min(gaps)])
    if measured != expected:
        raise ValueError("Cold-cost comparison differs from archived result")
    if first_draw_cost > gate_budget:
        raise ValueError("Shared budget cannot provide every task its first draw")
    purchased = sum(c <= gate_budget-first_draw_cost for c in accumulate(sorted(upgrades)))
    return dict(gate_budget=gate_budget, first_draw_cost=first_draw_cost, first_passes=first_passes,
                minimum_cost_for_all_pool_passes=first_draw_cost+sum(upgrades),
                pooled_oracle_passes=first_passes+purchased)
