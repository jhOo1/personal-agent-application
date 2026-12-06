"""Summarize frozen cells and paired contrasts without publishing records."""
from collections import Counter
import json
import sys
from pathlib import Path


def compare(pairs):
    valid=[(a,b) for a,b in pairs if a is not None and b is not None]
    return dict(assigned=len(pairs),paired=len(valid),total=[sum(v[i] for v in valid) for i in (0,1)],
                win=sum(b>a for a,b in valid),loss=sum(b<a for a,b in valid),
                net_bounds=[sum((b if b is not None else y)-(a if a is not None else x)
                                for a,b in pairs) for x,y in ((1,0),(0,1))])


def summarize(data):
    rows=data["rows"]
    assert len(rows)==len({r["uid"] for r in rows})==16
    contrasts=[("native_deployed_exposure","native_full"),("rp_deployed_exposure","rp_full"),
               ("native_deployed_exposure","rp_deployed_exposure"),("native_full","rp_full"),
               ("anchor","rp_full")]
    result={}
    for role in ("all","A","B","C"):
        cohort=[r["scores"] for r in rows if role=="all" or r["role"]==role]
        complete=[s for s in cohort if all(v is not None for v in s.values())]
        result[role]=dict(assigned=len(cohort),complete=len(complete),
            common_match={key:sum(s[key] for s in complete) for key in cohort[0]},
            interaction=sum(s["rp_full"]-s["rp_deployed_exposure"]-s["native_full"]+s["native_deployed_exposure"] for s in complete),
            paired={f"{a}_to_{b}":compare([(s[a],s[b]) for s in cohort]) for a,b in contrasts})
    ledger=data["ledger"]
    return dict(roles=result,dispatch=data["stats"],writer_cache=data["resolved_writer_requests"],
                requests=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))


if __name__=="__main__":
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_bytes())),indent=2))
