"""Export development scores and anonymous within-panel equivalence classes only."""
import json
from replay import ROOT, read
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows

cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
classes = {}
output = []
for r in sorted(assigned_rows(), key=lambda r:(r["family"],r["inputs"],r["stratum"])):
    card = cards[r["uid"]]
    assert card["domain"] == "RPEval"
    group = classes.setdefault(card["group"], len(classes))
    anchor = r["protected"] if card["sources"] and uses_specialist(card["task"]) else r["grounded"]
    output.append(dict(group=group, task=r["family"], task_history=r["inputs"], stratum=r["stratum"],
                       positions=r["positions"], scores=dict(anchor=anchor, empty=r["empty"], rp=r["rp"],
                       memadapter=r["memadapter"],protected=r["protected"])))
assert len(output)==151 and len(classes)==35
print(json.dumps(output,separators=(",",":")))
