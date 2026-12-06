"""Measure external redraw headroom within each task's observed cold Gate token cost."""
from collections import Counter, defaultdict
import json

from cold_single_gate import summarize
from ordinary_selection_capacity import passed
from recipient_select import inventory, run, sha


def compare(external_only=None, profile_rows=None):
    budgets = {}
    summarize(two_call_costs=budgets)
    rows, _ = inventory()
    index = {(r["uid"], r["method"], r["draw"]): r for r in rows}
    costs = {}
    for path in run.RUN.glob("wave-*/generation/execution/visible/*/record.json"):
        receipt = run.read(path)
        unit = receipt["unit"]
        uid, method, draw = unit["root_id"], unit["method"], unit["replicate"]
        if uid not in budgets or method != run.PAPER:
            continue
        assert sha(run.read(path.with_name("request.json"))) == receipt["request_sha256"]
        assert receipt["status"] == "OK" and receipt["usage"]["total_tokens"] > 0
        assert (uid, draw) not in costs
        costs[uid, draw] = receipt["usage"]["total_tokens"]
    coverage, outcomes, profiles = Counter(), Counter(), defaultdict(Counter)
    for uid, (budget, two_cost) in budgets.items():
        assert two_cost == costs[uid, 0] + costs[uid, 1]
        gate = index[uid, run.GATE, 0]
        g = passed(gate)
        cumulative, prefix = 0, []
        external = [index[uid, run.PAPER, d] for d in range(3)]
        for d, r in enumerate(external):
            assert r["old_strict_score"] and r["answer"]
            cumulative += costs[uid, d]
            if cumulative <= budget:
                prefix.append(passed(r))
        if profile_rows is not None:
            profile_rows[gate["profile_group"]].append(dict(
                gate_tokens=budget, gate_pass=g, external_tokens=[costs[uid, d] for d in range(3)],
                external_pass=[passed(r) for r in external]))
        coverage[len(prefix)] += 1
        affordable = int(any(prefix))
        if external_only is not None and affordable and not g:
            external_only.append(([index[uid, run.GATE, d] for d in range(3)], external[:len(prefix)]))
        unlimited = int(any(passed(r) for r in external))
        outcomes.update(tasks=1, gate=g, affordable_oracle=affordable, all_three_oracle=unlimited,
                        gate_only=int(g and not affordable), affordable_only=int(affordable and not g))
        profiles[gate["profile_group"]].update(tasks=1, gap=g-affordable)
    gap = outcomes["gate"] - outcomes["affordable_oracle"]
    deleted = [gap - r["gap"] for r in profiles.values()]
    return dict(affordable_draw_counts=coverage, compared=outcomes, profiles=len(profiles),
                leave_one_profile_gap=[min(deleted), max(deleted)])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--numeric-rows", action="store_true")
    args = parser.parse_args()
    if args.numeric_rows:
        by_profile = defaultdict(list)
        compare(profile_rows=by_profile)
        data = sorted((sorted(rows, key=json.dumps) for rows in by_profile.values()), key=json.dumps)
    else:
        data = compare()
    print(json.dumps(data, indent=2, sort_keys=True))
