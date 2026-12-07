"""Calculate joint and component outcomes on the same letters in all four arms."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])/"runs"/here.parent.name
metrics = run_path(str(here.parent/"selectivity_withdrawal_v1/summarize.py"))["metrics"]
def read(name):
    return json.loads((root/name/"private/SETTLED.json").read_bytes())
trial = read(here.name)
cells = {}
for study, column in (("recipient_move_letter_v1","FULL_DOSSIER"), ("letter_purpose_fact_window_v1","WINDOW")):
    for row in read(study)["rows"]:
        if row["method"]=="MOVES":
            cells[row["uid"],"selected_"+column]=metrics(row)
for row in trial["rows"]:
    cells[row["uid"],"all_"+row["method"]]=metrics(row)
uids = sorted({u for u,k in cells})
arms = ("all_FULL_DOSSIER","selected_FULL_DOSSIER","all_WINDOW","selected_WINDOW")
assert len(uids)==5 and len(cells)==20
totals={k:Counter() for k in arms}
pairs=[]
for u in uids:
    values=[cells[u,k] for k in arms]
    if any(v is None for v in values):
        pairs.append([None if v is None else v[-1] for v in values])
        continue
    for k,v in zip(arms,values):
        totals[k].update(dict(zip(("aar","aar_den","mr","mr_den","completeness","joint"),v)))
        totals[k]["paired"]+=1
    pairs.append([v[-1] for v in values])
ledger=trial["ledger"]
print(json.dumps(dict(assigned=5, arms=arms, complete_case=totals,
                      paired_joint=sorted(pairs,key=str),requests=len(ledger),
                      transport=Counter(r["status"] for r in ledger),
                      reported_tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                      unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)),indent=2))
