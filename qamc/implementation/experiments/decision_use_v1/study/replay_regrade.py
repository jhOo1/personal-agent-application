"""Paired changes on the common 600 assignments, separately by grader."""
from collections import defaultdict
from pathlib import Path
from random import Random
import json


def report(data):
    if len(data["clusters"])!=600 or len(set(data["clusters"]))!=185:
        raise ValueError("Invalid question groups")
    out={}
    for grader,rows in data["grades"].items():
        if len(rows)!=94:
            raise ValueError("Incomplete intervention grades")
        out[grader]={}
        for variant in ("verified","light","light_vs_verified"):
            cells=defaultdict(lambda:[0,0,0])
            wins=losses=0
            for q in data["clusters"]:
                cells[q][0]+=1
            for q,old,linked,light in rows:
                a,b=(linked if variant=="light_vs_verified" else old,
                     linked if variant=="verified" else light)
                cells[q][1]+=b[0]-a[0]
                cells[q][2]+=b[1]-a[1]
                wins+=b[0]>a[0]
                losses+=b[0]<a[0]
            blocks=[cells[q] for q in sorted(cells)]
            samples=[[],[]]
            rng=Random(20261215)
            for _ in range(10000):
                n,h,u=map(sum,zip(*rng.choices(blocks,k=185)))
                samples[0].append(100*h/n)
                samples[1].append(u/n)
            ci=[]
            for values in samples:
                values.sort()
                ci.append([round(values[i],2) for i in (250,9750)])
            out[grader][variant]=dict(wins=wins,losses=losses,macro=round((wins-losses)/6,4),
                         upb=round(sum(b[2] for b in blocks)/600,4),macro_ci=ci[0],upb_ci=ci[1])
    return out


if __name__=="__main__":
    print(json.dumps(report(json.loads(Path(__file__).with_name("regrade.json").read_bytes())),indent=2))
