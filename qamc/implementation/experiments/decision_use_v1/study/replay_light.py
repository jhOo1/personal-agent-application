"""Derive the light variant on the same 600 original RPEval assignments."""
from collections import defaultdict
from random import Random
from pathlib import Path
import json


def summary(rows,grades):
    if len(rows)!=600 or len(grades)!=42 or not set(grades)<={v[0] for v in rows}:
        raise ValueError("Unexpected selection")
    table=[]
    pairs=defaultdict(list)
    for key,qid,n,*x in rows:
        official=x[4:]
        if key in grades:
            if n!=1 or "-single-" not in key or grades[key][0]!=grades[key][1]:
                raise ValueError("Unexpected record")
            updated=grades[key]
        else:
            updated=official
        table.append([key,n,*updated])
        pairs[qid].append(updated[1]-x[1])
    if len(pairs)!=185 or sum(r[1] for r in table)!=1906:
        raise ValueError("Missing questions or preference positions")
    out={}
    for split in ("explicit","implicit",""):
        block=[r for r in table if r[0].startswith(split)]
        denom=len(block)
        m,h,s,u=[sum(r[i] for r in block) for i in range(2,6)]
        out[split or "overall"]=[round(v,2) for v in
            (100*m/sum(r[1] for r in block),100*h/denom,s/denom,u/denom)]
    keys=sorted(pairs)
    rng=Random(20261215)
    nums=[sum(pairs[k]) for k in keys]
    ns=[len(pairs[k]) for k in keys]
    draws=[]
    for _ in range(10000):
        ids=rng.choices(range(185),k=185)
        draws.append(100*sum(nums[i] for i in ids)/sum(ns[i] for i in ids))
    draws.sort()
    out.update(delta=round(sum(nums)/6,2),ci=[round(draws[i],2) for i in (250,9750)],
               totals=[sum(r[i] for r in table) for i in range(2,6)])
    return out


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    print(json.dumps(summary(json.loads((root/"des2gen_pairs.json").read_bytes())["rows"],
                             json.loads((root/"light_grades.json").read_bytes())),indent=2))
