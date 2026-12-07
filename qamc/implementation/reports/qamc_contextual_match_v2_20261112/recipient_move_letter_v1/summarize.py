from collections import Counter
import json
from pathlib import Path
import sys
from runpy import run_path

here = Path(__file__).resolve().parent
metrics = run_path(str(here.parent/"selectivity_withdrawal_v1/summarize.py"))["metrics"]
trial = json.loads((Path(sys.argv[1])/"runs"/here.parent.name/here.name/"private/SETTLED.json").read_bytes())
pairs = {}
for row in trial["rows"]:
    pairs.setdefault(row["uid"], {})[row["method"]] = metrics(row)
assert len(pairs)==5
totals = {arm:Counter() for arm in ("ORDINARY","MOVES")}
lower = upper = 0
for pair in pairs.values():
    a,b = [pair[k][-1] if pair[k] is not None else None for k in totals]
    lower += (b or 0) - (1 if a is None else a)
    upper += (1 if b is None else b) - (a or 0)
    if None in pair.values():
        continue
    for arm,data in pair.items():
        totals[arm].update(dict(zip(("aar","aar_den","mr","mr_den","completeness","joint"),data)))
        totals[arm]["paired"]+=1
ledger = trial["ledger"]
print(json.dumps(dict(assigned_pairs=len(pairs),complete_pairs=totals,assigned_difference=[lower,upper],
                      writer_statuses=dict(Counter(r["actor_status"] for r in trial["rows"])),
                      transport=dict(Counter(r["status"] for r in ledger)),requests=len(ledger),
                      reported_tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                      unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)),indent=2))
