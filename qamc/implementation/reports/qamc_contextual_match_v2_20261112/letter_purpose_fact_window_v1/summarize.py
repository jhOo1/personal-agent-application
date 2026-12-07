"""Summarize identical assigned development slots and retain unknown joint outcomes."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])/"runs"/here.parent.name
metrics = run_path(str(here.parent/"selectivity_withdrawal_v1/summarize.py"))["metrics"]
def settled(name):
    return json.loads((root/name/"private/SETTLED.json").read_bytes())
old=settled("recipient_move_letter_v1")
new=settled(here.name)
all_rows={(r["uid"],r["method"]):r for r in old["rows"]}
all_rows.update({(r["uid"],"WINDOW"):r for r in new["rows"]})
uids=sorted({u for u,arm in all_rows})
assert len(uids)==5 and len(all_rows)==15
totals={arm:Counter() for arm in ("ORDINARY","MOVES","WINDOW")}
bounds={arm:[0,0] for arm in ("ORDINARY","MOVES")}
paired_rows=[]
for u in uids:
    values={arm:metrics(all_rows[u,arm]) for arm in totals}
    paired_rows.append([values[arm] for arm in totals])
    for arm in bounds:
        a,b=values[arm],values["WINDOW"]
        bounds[arm][0]+=(b[-1] if b else 0)-(a[-1] if a else 1)
        bounds[arm][1]+=(b[-1] if b else 1)-(a[-1] if a else 0)
    if all(v is not None for v in values.values()):
        for arm,v in values.items():
            totals[arm].update(dict(zip(("aar","aar_den","mr","mr_den","completeness","joint"),v)))
            totals[arm]["paired"]+=1
ledger=new["ledger"]
if "--paired-rows" in sys.argv[2:]:
    print(json.dumps(sorted(paired_rows, key=lambda row: json.dumps(row)), indent=2))
    sys.exit()
print(json.dumps(dict(assigned=len(uids),three_way_paired=totals,assigned_joint_difference=bounds,
                      new_requests=len(ledger),transport=Counter(r["status"] for r in ledger),
                      reported_tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                      unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)),indent=2))
