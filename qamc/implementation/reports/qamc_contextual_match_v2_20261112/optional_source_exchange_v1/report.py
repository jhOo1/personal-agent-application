"""Summarize two-rubric pass bounds without disclosing private examples."""
import json
import sys
from collections import Counter

data=json.load(sys.stdin)
summary={}
def passed(values,n):
    if any(x is not None and x<n for x in values):
        return False
    return None if None in values else True

for direction in ("from_ignore","from_support"):
    c=Counter()
    for row in data["rows"]:
        arm=row[direction]
        home=passed(arm["home"],arm["home_n"])
        away=passed(arm["away"],arm["away_n"])
        c["home_pass"]+=home is True
        c["away_pass"]+=away is True
        c["shared_lower"]+=home is True and away is True
        c["shared_upper"]+=home is not False and away is not False
        c["home_pass_away_fail"]+=home is True and away is False
        other=row["from_support" if direction=="from_ignore" else "from_ignore"]
        c["switch_loses_target_pass"]+=passed(other["home"],other["home_n"]) is True and away is False
        c["switch_recovers_target_pass"]+=passed(other["home"],other["home_n"]) is False and away is True
    summary[direction]=c
result={k:v for k,v in data.items() if k!="rows"}
witness=Counter()
for row in data["rows"]:
    answers=[row[k] for k in ("from_ignore","from_support")]
    cells=[[passed(a["home"],a["home_n"]),passed(a["away"],a["away_n"])] for a in answers]
    witness["at_least_one_shared_lower"]+=any(all(v is True for v in c) for c in cells)
    witness["at_least_one_shared_upper"]+=any(all(v is not False for v in c) for c in cells)
    witness["both_home_pass"]+=all(c[0] is True for c in cells)
    witness["both_home_pass_both_away_fail"]+=all(c==[True,False] for c in cells)
result.update(pair_witness=witness,directions=summary, furnishing=[r for r in data["rows"] if r["furnishing"]])
print(json.dumps(result,indent=2))
