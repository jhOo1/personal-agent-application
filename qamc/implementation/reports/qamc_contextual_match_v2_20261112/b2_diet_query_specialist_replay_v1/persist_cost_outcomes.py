"""Link per-assignment replayed call counts to paired first-draw outcome records."""
import json
from collections import Counter, defaultdict

from check_fixed_gate import main
from deployment_cost import measure
from serve_scheduled import generate


def summarize():
    stages = {}
    original = measure(upstream=stages)
    scheduled = {}
    updated = measure(generate, upstream=scheduled)
    assert all(stages[key] == value for key, value in scheduled.items())
    calls = [Counter(uid for uid, tag in s) for s in (stages, scheduled)]
    bins = defaultdict(Counter)

    def observe(uid, category, passed, control):
        outcome = "win" if passed > control else "loss" if passed < control else "tie"
        for key in (category, "all"):
            counts = bins[key, outcome]
            counts.update(tasks=1, original=calls[0][uid]+1, scheduled=calls[1][uid]+1,
                          gate=2, anchor_pass=passed, gate_pass=control)

    from contextlib import redirect_stdout
    from io import StringIO
    with redirect_stdout(StringIO()) as buffer:
        main(persist_observer=observe)
    reported = json.loads(buffer.getvalue())["paired"]["PersistBench"]
    for name, costs in (("original", original), ("scheduled", updated)):
        assert sum(bins["all", outcome][name] for outcome in ("win", "loss", "tie")) == costs["persist_fixed_gate_intersection"]["dispatched_calls"]
    assert sum(v["anchor_pass"] for (k,_),v in bins.items() if k=="all") == reported["dispatched"]
    assert sum(v["gate_pass"] for (k,_),v in bins.items() if k=="all") == reported["fixed"]
    return {category:{outcome:counts for (k,outcome),counts in bins.items() if k==category}
            for category in sorted({key for key,_ in bins})}


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
