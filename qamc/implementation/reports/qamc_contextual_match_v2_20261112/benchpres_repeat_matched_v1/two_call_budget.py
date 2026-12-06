"""Compare cold Gate versus two Selectivity draws with a fixed zero-call tie break."""
from collections import Counter
import json

from cold_single_gate import summarize
from literal_letter_selector import choose
from partial_letter_bounds import verdict
from recipient_select import inventory, jobs, run


def compare():
    costs = {}
    summarize(two_call_costs=costs)
    assert len(costs) == 28
    rows,_ = inventory()
    index = {(r["uid"],r["method"],r["draw"]):r for r in rows}
    tasks = sorted({r["uid"] for r in rows})
    assert len(tasks) == 48
    pairs, metered = Counter(), Counter()
    manifests = {}
    for uid in tasks:
        first = index[uid,run.GATE,0]
        pool = [index[uid,run.PAPER,i] for i in (0,1) if index[uid,run.PAPER,i]["answer"]]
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
        pairs[f"{a}/{b}"] += 1
        if uid in costs:
            assert a in ("0","1") and b in ("0","1")
            gate,external = costs[uid]
            metered.update(tasks=1,gate_pass=int(a),selectivity_pass=int(b),
                           gate_tokens=gate,selectivity_tokens=external,
                           external_cheaper=int(external<gate))
    return dict(assignments=len(tasks), gate_then_selectivity=pairs, cost_complete=metered)


if __name__ == "__main__":
    print(json.dumps(compare(),indent=2,sort_keys=True))
