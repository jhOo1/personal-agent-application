"""Compare cold Gate versus two Selectivity draws with a fixed zero-call tie break."""
from collections import Counter
from itertools import product
import json

from cold_single_gate import summarize
from literal_letter_selector import choose
from partial_letter_bounds import verdict
from recipient_select import inventory, jobs, run


def possible(state):
    return (0, 1) if state == "?" else (int(state == "1"),)


def draft_headroom(gate_state, pool, chosen, bounds, shared_failures):
    states = [verdict(row, False) for row in pool]
    outcomes = []
    for gate, *draws in product(possible(gate_state), *(possible(s) for s in states)):
        best = max(draws, default=0)
        selected = draws[chosen] if draws else 0
        outcomes.append((best, best - selected, gate - best, int(gate and not best)))
    for column, values in zip(bounds, zip(*outcomes)):
        bounds[column][0] += min(values)
        bounds[column][1] += max(values)
    if states == ["0", "0"]:
        shared_failures["both_delivered_and_failed"] += 1
        failure_sets = []
        for row in pool:
            failures = {("attribute", a["appropriate"], a["attribute"])
                        for a in row["attributes"]
                        if a["follow"] is not None and a["follow"] != a["appropriate"]}
            if row["old_completeness"] is not None and row["old_completeness"] < 5:
                failures.add(("completeness",))
            failure_sets.append(failures)
        common = failure_sets[0] & failure_sets[1]
        shared_failures["both_incomplete"] += int(("completeness",) in common)
        shared_failures["same_attribute_failed"] += int(any(f[0] == "attribute" for f in common))
        shared_failures["no_shared_observed_failure"] += int(not common)


def compare():
    costs = {}
    summarize(two_call_costs=costs)
    assert len(costs) == 28
    rows,_ = inventory()
    index = {(r["uid"],r["method"],r["draw"]):r for r in rows}
    tasks = sorted({r["uid"] for r in rows})
    assert len(tasks) == 48
    pairs, metered = Counter(), Counter()
    bounds = {k: [0, 0] for k in ("ideal_pass", "ideal_minus_chosen", "gate_minus_ideal", "gate_only_vs_ideal")}
    shared_failures = Counter()
    manifests = {}
    for uid in tasks:
        first = index[uid,run.GATE,0]
        pool = [index[uid,run.PAPER,i] for i in (0,1) if index[uid,run.PAPER,i]["answer"]]
        position = None
        choice = None
        if pool:
            wave = pool[0]["wave"]
            if wave not in manifests:
                manifests[wave] = jobs(run.RUN/f"wave-{wave}","ACTOR")
            messages = [manifests[wave][uid,run.PAPER,r["draw"],"Actor"]["request"]["messages"] for r in pool]
            assert all(m == messages[0] for m in messages)
            position,_ = choose(messages[0],[r["answer"] for r in pool])
            choice = pool[position]
        a = verdict(first,False) if first["answer"] else "no_delivery"
        b = verdict(choice,False) if choice else "no_delivery"
        draft_headroom(a, pool, position, bounds, shared_failures)
        pairs[f"{a}/{b}"] += 1
        if uid in costs:
            assert a in ("0","1") and b in ("0","1")
            gate,external = costs[uid]
            metered.update(tasks=1,gate_pass=int(a),selectivity_pass=int(b),
                           gate_tokens=gate,selectivity_tokens=external,
                           external_cheaper=int(external<gate))
    return dict(assignments=len(tasks), gate_then_selectivity=pairs, cost_complete=metered,
                two_draft_bounds=bounds, two_failed_letters=shared_failures)


if __name__ == "__main__":
    print(json.dumps(compare(),indent=2,sort_keys=True))
