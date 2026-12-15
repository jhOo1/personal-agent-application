"""Recompute the separate draft-screen experiment using only the score ledger."""
import json
from collections import Counter
from pathlib import Path
from fractions import Fraction
from random import Random

RULES=("rank","need","link","positive","positive_link","graded")


def value(r,rule):
    scope=r["order"]=="BCA"
    n=r["need"] or 0
    if rule=="need":
        return n
    if not scope:
        return 0
    return {"rank":1, "link":1+int(r["link"]), "positive":int(n>0),
            "positive_link":1+int(r["link"]) if n else 0, "graded":n}[rule]


def expect(cells,k):
    a,b,u,v=cells
    return (Fraction(min(k,b)*v,b) if b else 0)+(Fraction(min(max(k-b,0),a)*u,a) if a else 0)


def summarize(rows,judge):
    def outcome(r):
        before,after=r[judge]
        return after-before
    eligible=[r for r in rows if r["order"]=="BCA"]
    positive=[r for r in eligible if r["need"]]
    links=[r for r in eligible if r["link"]]
    k=min(len(positive),len(links))
    def results(group):
        hits=Counter(outcome(r) for r in group)
        return len(group),hits[1],hits[-1]
    print(judge,"K",k,"count, gains, losses")
    for order,n in [("BCA",0),("BCA",1),("BCA",2),("BAC",1),("BAC",2)]:
        part=[r for r in rows if (r["order"],r["need"])==(order,n)]
        print(order,n,results(part),"linked",results([r for r in part if r["link"]]))
    for name,group in [("links",links),("rank",eligible),("positive",positive)]:
        print(name,results(group))
    population=[(int(r["order"]=="BCA" and bool(r["link"])),
                 int(r["order"]=="BCA" and bool(r["need"])),outcome(r) if judge in r else 0,
                 tuple(value(r,m) for m in RULES) if judge in r else ()) for r in rows]
    def outcomes(sample,cap=None):
        totals=[[0,0,0,0] for _ in RULES]
        nl=np=0
        for link,positive_flag,net,levels in sample:
            nl+=link
            np+=positive_flag
            for t,p in zip(totals,levels):
                if p:
                    t[p-1]+=1
                    t[p+1]+=net
        return [expect(t,min(nl,np) if cap is None else cap) for t in totals]
    print("Expected net gains",RULES)
    for cap in sorted({k, *((len(eligible)*i+3)//4 for i in range(1,5))}):
        print(cap,[round(float(v),5) for v in outcomes(population,cap)])
    rng=Random(20261215)
    draws=[[] for _ in RULES[:-1]]
    for _ in range(10000):
        values=outcomes(rng.choices(population,k=len(rows)))
        for i,dist in enumerate(draws):
            dist.append(float(100*(values[-1]-values[i])/len(rows)))
    for name,dist in zip(RULES[:-1],draws):
        dist.sort()
        print("Graded minus",name,"pp",round(dist[250],2),round(dist[9750],2))


if __name__=="__main__":
    panel=json.loads(Path(__file__).with_name("screen.json").read_bytes())
    if len(panel)!=361 or sum("Qwen" in r and "DeepSeek" in r for r in panel)!=170:
        raise ValueError("Incomplete ledger")
    for judge in ("Qwen","DeepSeek"):
        summarize(panel,judge)
