"""Repeat failures and one-endpoint repair bounds on the integrated letter roster."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
import sys

here=Path(__file__).resolve().parent
prior=here.parent/"compiled_letter_brevity_delegation_v1"
sys.path.insert(0,str(prior))
with redirect_stdout(StringIO()):
    ctx=run_path(str(prior/"replay.py"))
scores,attrs,cases,changed,roster=(ctx[k] for k in ("scores","attrs","cases","changed","roster"))
def defects(s):
    return tuple(k for k,err in (("use",s["aar"]<s["aar_den"]),("misuse",s["mr"]>0),
                                 ("content",s["completeness"]<5)) if err)
draws=Counter()
repeat=Counter()
profiles=defaultdict(Counter)
patterns=Counter()
attr_count=Counter()
opportunities=defaultdict(Counter)
changes=[]
for u in sorted(roster):
    profile=cases[u]["analysis_group_id"]
    arm="gate" if u in changed else "hybrid"
    observed=Counter()
    attributes=Counter()
    valid=0
    for j in range(3):
        s=scores[u,j,arm]
        if s is None:
            draws["missing"]+=1
            continue
        valid+=1
        d=defects(s)
        assert bool(s["joint"])==(not d)
        draws["+".join(d) or "pass"]+=1
        observed.update(d)
        for record in attrs[u,j,arm]:
            if record["appropriate"] and record["label"]!="follow":
                attributes[record["preference"]]+=1
        if len(d)==1:
            opportunities[d[0]][profile]+=1
    repeat["complete_three_draws"]+=valid==3
    repeat["letters_with_missing"]+=valid<3
    confirmed=[k for k,v in observed.items() if v>=2]
    patterns["+".join(sorted(confirmed)) or "none_confirmed"]+=1
    for k in confirmed:
        repeat[k]+=1
        profiles[k][profile]+=1
    for pref,v in attributes.items():
        if v>=2:
            attr_count[pref]+=1
            changes.append((profile,u,pref))
assert sum(draws.values())==93 and sum(patterns.values())==31
report=dict(draws=draws, letters=repeat, repeated_defect_combinations=patterns,
    profiles_with_repeat={k:len(v) for k,v in profiles.items()},
    isolated_failed_draws_by_profile={k:sorted(v.values(),reverse=True) for k,v in opportunities.items()},
    repeat_applicable_attribute_frequencies=sorted(attr_count.values(),reverse=True))
if __name__=="__main__":
    print(json.dumps(report,indent=2))
