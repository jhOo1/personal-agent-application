"""Fit a no-score imitation of the registered grounding decision."""
from collections import Counter
import json
from pathlib import Path

here = Path(__file__).resolve().parent
pin = json.loads((here.parents[2] / "runs" / here.parent.name /
                  (here.name + "_deployment") / "private/FROZEN.json").read_text())
total, compact = Counter(), Counter()
for _, _, digest in pin["grid"]:
    packet = json.loads(pin["bodies"][digest]["messages"][1]["content"])
    ids = {record["memory_id"] for record in packet["history"]}
    assert len(ids) == len(packet["history"])
    total[len(ids)] += 1
    compact[len(ids)] += ids <= set(packet["uses"].get("grounding", []))
assert sum(total.values()) == 73 and sum(compact.values()) == 48
print(json.dumps({"compact_sizes":sorted(n for n in total if compact[n]*2 > total[n]),
                  "eligible_by_size":total,"grounded_by_size":compact}, indent=2, sort_keys=True))
