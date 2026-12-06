"""Replay two previously checked first-draw endpoints; publish aggregate counts only."""
import json
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO

from check_fixed_gate import main
from choice_budget import use_scheduled
from deployment_cost import measure
from replay import ROOT, read
from serve_scheduled import generate


def evaluate():
    cards = read(ROOT / "b2_direct_packet_v1/private/FROZEN.json")["cards"]
    choices = {u: use_scheduled(c["task"]["query"]) for u, c in cards.items()
               if c["domain"] == "PersistBench"}
    stages = {}
    measure(generate, upstream=stages)
    counts = Counter(uid for uid, stage in stages)
    strata = defaultdict(Counter)
    gains = Counter()

    def observe(uid, category, scheduled, gate):
        choice = choices[uid]
        cost = counts[uid] + 1
        for key in (category, "total"):
            strata[key].update(n=1, scheduled_tasks=int(choice), candidate=scheduled if choice else gate,
                               gate=gate, scheduled=scheduled, candidate_calls=cost if choice else 2,
                               gate_calls=2, scheduled_calls=cost)
        gains[(scheduled - gate, choice)] += 1

    with redirect_stdout(StringIO()):
        main(persist_observer=observe)
    total = strata["total"]
    fraction = total["scheduled_tasks"] / total["n"]
    return dict(assigned=len(choices), assigned_scheduled=sum(choices.values()), paired=strata,
                discrepancies=[dict(scheduled_minus_gate=k, used_scheduled=c, n=n)
                               for (k,c),n in sorted(gains.items())],
                random_expected_passes=total["gate"] + fraction*(total["scheduled"] - total["gate"]),
                random_expected_calls=total["gate_calls"] + fraction*(total["scheduled_calls"] - total["gate_calls"]))


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2, sort_keys=True))
