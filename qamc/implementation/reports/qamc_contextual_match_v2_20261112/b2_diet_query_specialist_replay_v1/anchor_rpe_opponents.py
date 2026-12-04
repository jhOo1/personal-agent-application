"""Match current anchor to archived comparators on the same assignments and tracks."""
import json

from replay import ROOT, read
from serve_specialist import uses_specialist
from shared_scope_full_panel import assigned_rows

rows = assigned_rows()
cards = read(ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
for row in rows:
    card = cards[row["uid"]]
    row["anchor"] = row["protected"] if card["sources"] and uses_specialist(card["task"]) else row["grounded"]
arms = ("anchor","rp","memadapter","empty","protected")
common = [r for r in rows if all(None not in r[a] for a in arms)]
assert len(rows) == 151
result = {}
for label, sub in [("all",common), *[(s,[r for r in common if r["stratum"]==s])
                                      for s in ("all_A","B_only","contains_C")]]:
    result[label] = dict(tasks=len(sub), positions=sum(r["positions"] for r in sub),
        matches={a:[sum(r[a][i] for r in sub) for i in range(2)] for a in arms})
print(json.dumps(result,indent=2))
