"""Sharp envelopes for every length-dependent, answer-blind check policy."""
from fractions import Fraction as F
from itertools import combinations
from math import comb
from pathlib import Path
from inspection import q, g

METHODS = ["QAMC","DES2GEN","RP","MEMGATE","MEMADAPTER"]


def score(r, m, k, upper):
    c=r["scores"][m].get("Micro")
    if c is None:
        status=r.get("status",{}).get(m,"UNKNOWN")
        return int(upper and not status.startswith("INVALID"))
    return F(comb(c,k),comb(r["positions"],k))


def pair(rows, m, n):
    depth={}
    for length in sorted({r["positions"] for r in rows}):
        group=[r for r in rows if r["positions"]==length]
        depth[length]=[[sum(score(r,m,k,u)-score(r,n,k,not u) for r in group)
                        for k in range(1,length+1)] for u in (False,True)]
    ns=sum(r["positions"]==1 for r in rows)
    results={}
    for policy in ["one","all","common","free"]:
        bounds=[]
        for u,op in enumerate((min,max)):
            single=F(depth[1][u][0],ns)
            def at(k):
                return sum(v[u][min(k,length)-1] for length,v in depth.items() if length>1)
            if policy=="free":
                multi=sum(op(v[u]) for length,v in depth.items() if length>1)
            elif policy=="common":
                multi=op(at(k) for k in range(1,max(depth)+1))
            else:
                multi=at(1 if policy=="one" else max(depth))
            bounds.append((single,F(multi,len(rows)-ns)))
        results[policy]=bounds
    return results,depth


def point(v,p=F(1,2)):
    return (1-p)*v[0]+p*v[1]


def fmt(x):
    return f"{float(x*100):.3f}"


def run():
    extra=[]
    out=["# Stability across check depths", "",
         "All entries are signed differences in percentage points at a 50% multi-request mix. "
         "Common uses a single cap across lengths. Adaptive permits a separate depth at each length. "
         "Either rule uses the same depths for every system. Assigned results give invalid deliveries "
         "zero and allow unresolved outcomes any value in [0,1]. Matched results use five-way valid requests.", ""]
    for name,data in [("Qwen",q),("GPT-4.1",g)]:
        for mode,rows in [("Matched",[r for r in data if all(s.get('Micro') is not None for s in r['scores'].values())]),
                          ("Assigned",data)]:
            print(name,mode)
            out += [f"## {name} {mode}","",
                    "| First minus second | One | All | Common | Adaptive | Radius |",
                    "|---|---|---|---|---|---|"]
            for m,n in combinations(METHODS,2):
                res,depth=pair(rows,m,n)
                vals=[(point(a),point(b)) for a,b in res.values()]
                for i in range(3):
                    assert vals[3][0]<=vals[i][0]<=vals[i][1]<=vals[3][1]
                assert vals[2][0]<=vals[0][0]<=vals[0][1]<=vals[2][1]
                lo,hi=vals[-1]
                radius=F(0)
                if lo>0 or hi<0:
                    s,v=res['free'][int(hi<0)]
                    radius=abs(s/(s-v)-F(1,2)) if s*v<=0 else F(1,2)
                label=m+" vs "+n
                values=[fmt(x) if x==y else f"[{fmt(x)}, {fmt(y)}]" for x,y in vals]
                out += [f"| {label} | "+" | ".join(values+[fmt(radius)])+" |"]
                print(label,*values,fmt(radius))
                if (m,n)==("QAMC","DES2GEN") or (lo<0<hi):
                    ns=sum(r["positions"]==1 for r in rows)
                    nm=len(rows)-ns
                    for u,op in enumerate((min,max)):
                        def at(rule):
                            return depth[1][u][0]/(2*ns)+sum(v[u][rule(l)-1] for l,v in depth.items() if l>1)/(2*nm)
                        caps=[at(lambda l: min(l,k)) for k in range(1,11)]
                        witness={l:v[u].index(op(v[u]))+1 for l,v in depth.items()}
                        assert at(witness.get)==vals[-1][u]
                        assert op(caps)==vals[2][u]
                        if mode=="Assigned" and name=="GPT-4.1" and m=="QAMC" and n=="DES2GEN":
                            extra.append(f"- Assigned GPT-4.1 {label}, {op.__name__} by cap 1 to 10 (pp): "+", ".join(map(fmt,caps)))
                        if mode=="Matched" and lo<0<hi:
                            extra.append(f"- Matched {name} {label}, {op.__name__} depth by length 1 to 10: "+str(list(witness.values())))
                            extra.append("  Thresholds checking one through length t then all, t=1 to 10 (pp): "
                                         +", ".join(fmt(at(lambda l: 1 if l<=t else l)) for t in range(1,11)))
                    if mode=="Matched" and m=="QAMC" and n=="DES2GEN":
                        extra.append(f"- Matched {name} {label}: up to {int(lo*min(ns,nm))} paired answer regrades "
                                     "cannot reverse the ranking at the central mix.")
            out += [""]
    out.append("Radius is the distance in percentage points from a 50% mix to the nearest tie "
               "under any adaptive rule or allowed completion, capped at 50. Zero denotes no strict guarantee at the center.")
    out += ["","## Extremal checks and perturbations","",*extra]
    Path(__file__).with_name("STABILITY.md").write_text("\n".join(out)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    run()
