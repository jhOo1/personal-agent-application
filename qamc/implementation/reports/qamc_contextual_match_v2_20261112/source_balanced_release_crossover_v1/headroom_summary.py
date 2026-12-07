"""Compute complete-case ceilings and bounds for observations missing from the six-way table."""
import json
from pathlib import Path

def summarize(rows, methods):
    common = [r for r in rows if all(r["scores"][m] is not None for m in methods)]
    counts = [sum(r["scores"][m]["count"] for r in common) for m in methods]
    full = [sum(r["scores"][m]["full"] for r in common) for m in methods]
    oracle = sum(max(r["scores"][m]["count"] for m in methods) for r in common)
    any_full = sum(any(r["scores"][m]["full"] for m in methods) for r in common)
    return dict(common=len(common),positions=sum(r["positions"] for r in common),
                counts=dict(zip(methods,counts)),full=dict(zip(methods,full)),oracle=oracle,
                any_full=any_full,extra_full=any_full-full[0])

if __name__=="__main__":
    data=json.loads(Path(__file__).with_name("SPECIALIST_HEADROOM.json").read_text())
    rows=data["rows"]
    original=["qamc","rp","memadapter"]
    methods=original+sorted(set(rows[0]["scores"])-set(original))
    for group in ["all","all_A","B_only","contains_C","alternative"]:
        eligible=[r for r in rows if group=="all" or group==r["stratum"] or (group=="alternative" and r["alternative"])]
        for systems in (original, methods):
            print(group,len(eligible),json.dumps(summarize(eligible,systems)))
    # Bounds on recoverable full answers, including an available witness even
    # when another arm failed. If the incumbent failed to deliver, keep unknown.
    lower=upper=0
    for r in rows:
        grades=r["scores"]
        incumbent=grades["qamc"]
        if incumbent and incumbent["full"]:
            continue
        alternatives=[grades[m] for m in methods[1:]]
        any_success=any(x and x["full"] for x in alternatives)
        lower+=int(incumbent is not None and any_success)
        upper+=int(any_success or None in alternatives)
    print("assigned full-gain bounds",lower,upper)
