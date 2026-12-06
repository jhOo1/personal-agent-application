"""Aggregate the two frozen arms, retaining every assignment in missing-score bounds."""
import json
import sys
from collections import Counter
from pathlib import Path


def aggregate(settled):
    pairs = {}
    for row in settled["rows"]:
        arms = pairs.setdefault(row["uid"], {})
        assert row["arm"] not in arms
        arms[row["arm"]] = row
    assert len(pairs) == 24
    result = {}
    for role in ("all", "A", "B", "C"):
        tab = Counter()
        counts = Counter()
        sums = {}
        lower = upper = 0
        for arms in pairs.values():
            a,b = (arms[key] for key in ("ORDINARY","SCOPE"))
            assert a["role"] == b["role"]
            if role != "all" and role != a["role"]:
                continue
            counts["assigned"] += 1
            x,y = (r["score"] for r in (a,b))
            lower += (y["matched"] if y else 0) - (x["matched"] if x else 1)
            upper += (y["matched"] if y else 1) - (x["matched"] if x else 0)
            if x is None or y is None:
                continue
            counts["paired"] += 1
            tab[f'{x["matched"]}{y["matched"]}'] += 1
            for key in ("OPB","UPB","FM"):
                values=sums.setdefault(key,[0,0])
                for i,s in enumerate((x,y)):
                    values[i] += s["severity"][key]
        result[role]=dict(counts=counts,transitions=tab,severity=sums,net_bounds=[lower,upper])
    ledger=settled["ledger"]
    return dict(roles=result,dispatch=settled["stats"],status=Counter(r["status"] for r in ledger),
                tokens=sum((r.get("usage") or {}).get("total_tokens",0) or 0 for r in ledger),
                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))


if __name__ == "__main__":
    print(json.dumps(aggregate(json.loads(Path(sys.argv[1]).read_bytes())),indent=2))
