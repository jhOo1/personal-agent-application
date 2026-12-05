"""Bound the full development allocation using partial original letter grades."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from freeze_reflection import inventory, run
from partial_letter_bounds import verdict


def analyze(rows):
    previous = run.read(Path(__file__).with_name("POOL_COMPARISON.json"))
    totals = defaultdict(Counter)
    patterns = Counter()
    for uid in sorted({r["uid"] for r in rows}):
        six = [r for r in rows if r["uid"] == uid]
        assert len(six) == 6
        if all(r["old_strict_score"] for r in six):
            continue
        pair = []
        for tag, method in (("gate", run.GATE), ("selectivity", run.PAPER)):
            draws = [r for r in six if r["method"] == method]
            assert len(draws) == 3
            available = [verdict(r,False) for r in draws if r["answer"]]
            potential = [verdict(r,False) for r in draws]
            counts = totals[tag]
            counts[f"available_{len(available)}"] += 1
            # Delivery-only policy: deliver any available letter; empty pools fail.
            lower = int(bool(available) and all(v == "1" for v in available))
            upper = int(any(v != "0" for v in available))
            counts["delivery_lower"] += lower
            counts["delivery_upper"] += upper
            # Unknown missing generations could pass or fail in a counterfactual run.
            counts["potential_lower"] += int(all(v=="1" for v in potential))
            counts["potential_upper"] += int(any(v!="0" for v in potential))
            pair.append(f"{lower}-{upper}")
        patterns["/".join(pair)] += 1
    assert sum(patterns.values()) == 16
    output = {}
    for rule in ("delivery", "potential"):
        a,b = [(previous["totals"][tag]["selected_joint"] + totals[tag][rule+"_lower"],
                previous["totals"][tag]["selected_joint"] + totals[tag][rule+"_upper"])
               for tag in ("gate","selectivity")]
        output[rule] = dict(gate=a,selectivity=b,net_bounds=[a[0]-b[1],a[1]-b[0]])
    return dict(assigned=48,choices_observed=32,remaining=totals,unselected_joint_bounds=patterns,overall=output)


if __name__=="__main__":
    print(json.dumps(analyze(inventory()[0]),sort_keys=True,indent=2))
