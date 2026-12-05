"""Summarize paired score changes and all calls, keeping incomplete verdicts unresolved."""
import json
from collections import Counter
from itertools import product
from pathlib import Path
import sys

from trial import main, load


def summarize(runs):
    report=main(runs,"report")
    base=runs/"crossed_action_validity_v1"
    costs={}
    for stage in ("proposal","verification","grades"):
        receipts=[load(p) for p in (base/stage).glob("*/receipt.json")]
        costs[stage]=dict(calls=len(receipts),statuses=Counter(r["status"] for r in receipts),
                          missing_usage=sum(not r.get("usage") for r in receipts),
                          reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts))
    report["costs"]=costs
    totals={}
    for pattern,count in report["patterns"].items():
        votes=pattern.split("/")
        vals=[(1,) if v=="pass" else (0,) if v=="fail" else (0,1) for v in votes]
        options={}
        for a,b,c,d,e,f in product(*vals):
            for name,stat in dict(primary=int((a,b,c,d,e,f)==(1,1,1,1,0,1)),original_shared=a*b,
                                  allowed_shared=c*d,allowed_minus_violating_restrictive=c-e,
                                  allowed_minus_violating_other=d-f,selective_difference=(c-e)-(d-f),
                                  violating_shared=e*f).items():
                options.setdefault(name,[]).append(stat)
        for name,values in options.items():
            bound=totals.setdefault(name,[0,0])
            bound[0]+=count*min(values);bound[1]+=count*max(values)
    report["bounds"]=totals
    assert sum(report["counts"].values())==report["assigned"]==24
    assert sum(report["patterns"].values())==report["counts"]["verified"]
    assert costs["grades"]["calls"]==4*report["counts"]["verified"]
    return report

if __name__=="__main__":
    print(json.dumps(summarize(Path(sys.argv[1])),sort_keys=True,indent=2))
