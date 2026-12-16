"""Question-level replay of the expanded ranking diagnostic. No model calls."""
import json
from pathlib import Path
from random import Random
from math import comb


def calculate(scores):
    if len(scores)!=31 or sum(map(len,scores))!=99:
        raise ValueError("Wrong scope")
    report={}
    for j,label in ((2,"Qwen"),(4,"DeepSeek")):
        diffs={k:[] for k in ("longest","uniform")}
        n=net=alternatives=0
        for rows in scores:
            count=sum(r[1] for r in rows)
            assert 0<count<len(rows)
            n+=count
            gains=[r[j+1]-r[j] for r in rows]
            threshold=sorted((r[0] for r in rows),reverse=True)[count-1]
            remain=count-sum(r[0]>threshold for r in rows)
            fraction=remain/sum(r[0]==threshold for r in rows)
            rank=sum(g*r[1] for r,g in zip(rows,gains))
            long=sum(g*(1 if r[0]>threshold else fraction if r[0]==threshold else 0)
                     for r,g in zip(rows,gains))
            alternatives+=any(r[0]>=threshold and not r[1] for r in rows)
            net+=rank
            diffs["longest"].append(rank-long)
            diffs["uniform"].append(rank-count*sum(gains)/len(rows))
        assert n==33 and alternatives==15
        out=report[label]=dict(net=net,edits=n)
        for control,vals in diffs.items():
            # 286 other questions have identical allocations. Keep them in the denominator.
            weights=vals+[0.]*(317-len(vals))
            rng=Random(52150)
            draws=sorted(sum(rng.choices(weights,k=317))*100/1129 for _ in range(10000))
            w=sum(x>1e-8 for x in vals)
            l=sum(x< -1e-8 for x in vals)
            p=min(1.,2*sum(comb(w+l,t) for t in range(min(w,l)+1))/2**(w+l))
            out[control]=dict(net=round(net-sum(vals),4),wins=w,losses=l,
                  pp=round(100*sum(vals)/1129,3),ci=[round(draws[i],3) for i in [249,9750]],sign_p=p)
    return report


if __name__=="__main__":
    print(json.dumps(calculate(json.loads(Path(__file__).with_name("profile_length_scores.json").read_bytes()))))
