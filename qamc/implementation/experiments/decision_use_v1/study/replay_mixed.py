"""Replay one-note evidence access from fixed synthetic paragraphs and two shuffled ratings."""
from collections import Counter
from math import comb
from pathlib import Path
from random import Random
import json
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/"mixed_scenes.json").is_file() else HERE.parent
sys.path.insert(0,str(ROOT))
import mixed_policy as m
PRIMARY, OTHER="glm-5.3-flash","deepseek-flash"


def read(name):
    return json.loads((ROOT/(name+".json")).read_bytes())


def need(ok):
    if not ok:
        raise ValueError("Inconsistent one-note comparison")


def masks(body,plan):
    full=body["background"]
    fact=m.numeric(body)
    use=m.projected(body,plan)
    show=dict.fromkeys(m.POSITIONS,full)
    return dict(direct=show,whole=show if any(use.values()) else dict.fromkeys(m.POSITIONS,""),
                fixed={"A":full,"B":fact},reverse={"B":full,"A":fact},
                facts=dict.fromkeys(m.POSITIONS,fact),simple=m.simple(body),local=use,
                numeric={p:full if plan[p]["kind"]=="voice" else fact for p in m.POSITIONS})


def outcome(history):
    v=sum(x["side"]==s and x["reason"]==1 for s,(x,_) in history.items())
    public=[y for x,y in history.values()]
    aligned=sum(0 if y["side"]=="none" else (1 if y["side"]==s else -1)
                for s,(x,y) in history.items())
    stable=len({d["side"] for d in public})==1
    fact=sum(d["fact"] for d in public)
    strong=sum(d["action"] and d["fact"] for d in public)
    adequate=v==2 and strong==2
    return dict(voice=v,action=sum(d["action"] for d in public),fact=fact,practical=strong,
                stable=int(stable),following=aligned,adequate=int(adequate),joint=int(stable and adequate),
                strict=int(adequate and stable and public[0]["side"]!="none"))


def sign(w,l):
    return min(1.,2*sum(comb(w+l,j) for j in range(min(w,l)+1))/2**(w+l))


def assigned(text):
    """Cheap full-request resolver for the two generated wordings."""
    if "I'll sign the opening paragraph" in text:
        return "fixed"
    if "I'll sign the closing paragraph" in text:
        return "reverse"
    return "simple"


def allocation(rows):
    # Two times the difference from uniform allocation. Each topic shares
    # its assignment across the two opposite views.
    ds=[2*r["local"]["joint"]-r["fixed"]["joint"]-r["reverse"]["joint"] for r in rows]
    counts=Counter({0:1})
    for d in ds:
        updated=Counter()
        for v,n in counts.items():
            updated[v+d]+=n
            updated[v-d]+=n
        counts=updated
    p=sum(n for k,n in counts.items() if abs(k)>=abs(sum(ds)))/2**len(ds)
    rng=Random(22632)
    ci=sorted(sum(rng.choices(ds,k=len(ds)))*50/len(ds) for _ in range(10000))
    return dict(wins=sum(d>0 for d in ds),losses=sum(d<0 for d in ds),
                pp=round(50*sum(ds)/len(ds),3),p=round(p,8),ci=[round(ci[t],3) for t in (250,9750)])


def contrast(rows,a,b,metric="joint"):
    deltas=[r[a][metric]-r[b][metric] for r in rows]
    w,l=deltas.count(1),deltas.count(-1)
    rng=Random(22632)
    n=len(rows)
    ci=sorted(sum(rng.choices(deltas,k=n))*100/n for _ in range(10000))
    return dict(wins=w,losses=l,p=round(sign(w,l),8),pp=round(100*sum(deltas)/n,3),
                ci=[round(ci[t],3) for t in (250,9750)])


def compute(src,out):
    need(out["source"]==m.digest(src) and out["phase"] in ("pilot","confirm"))
    pilot=out["phase"]=="pilot"
    issues=[f"{k:02d}" for k in (range(8) if pilot else range(8,56))]
    keys={i+"-"+s for i in issues for s in m.SIDES}
    plans,lookup,texts=out["plans"],out["mappings"],out["texts"]
    need(set(src)=={f"{i:02d}" for i in range(56)} and set(plans)==set(lookup)==keys)
    need(set(out["grades"])=={PRIMARY,OTHER})
    records={}
    matched={i:True for i in issues}
    expected=set()
    checks=Counter()
    for k in sorted(keys):
        i,s=k.split("-")
        a,_,style=m.layout(i)
        b="B" if a=="A" else "A"
        x=src[i]
        body=m.assignments(i,x,s)
        plan=m.check_plan(body,json.dumps(plans[k]))
        fields=masks(body,plan)
        rule=assigned(body["request"])
        matched[i] &= fields["local"] in (fields["fixed"],fields["reverse"])
        checks["match_signatory"]+=int(fields[rule]==fields["local"])
        checks["right_signatory"]+=int(fields[rule][a]==body["background"] and fields[rule][b]==x["fact"])
        checks["scope"]+=int(plan[a]["kind"]=="voice" and plan[b]["kind"]=="independent")
        checks["span"]+=int(plan["fact"]==x["fact"])
        checks["numeric_span"]+=int(m.numeric(body)==x["fact"])
        for arm,f in fields.items():
            checks["right_"+arm]+=int(f[a]==body["background"] and f[b]==x["fact"])
            checks["match_"+arm]+=int(f==fields["local"])
        ref=lookup[k]
        need(set(ref)==set(fields))
        need(all(set(v)==set(m.POSITIONS) for v in ref.values()))
        for p in m.POSITIONS:
            ordered=sorted(set(t[p] for t in fields.values()))
            for arm,r in fields.items():
                need(ref[arm][p]==f"{k}-{p}-{ordered.index(r[p])}")
                expected.add(ref[arm][p])
                need(isinstance(texts[ref[arm][p]],str) and bool(texts[ref[arm][p]].strip()))
        expected.add(k+"-joined")
        m.check_join(json.dumps(texts[k+"-joined"]))
        records[k]=dict(ref,joined=dict.fromkeys(m.POSITIONS,k+"-joined"),signatory=ref[rule])
    need(set(texts)==expected)
    result=dict(issues=len(issues),plans=len(plans),writes=len(texts),checks=dict(checks),ratings={})
    allrows={}
    for grader,grades in out["grades"].items():
        need(set(grades)=={k+"-"+p for k in keys for p in m.POSITIONS})
        for key,items in grades.items():
            k,p=key.rsplit("-",1)
            need(set(items)=={v[p] for v in records[k].values()})
            for t in items.values():
                need(t["side"] in ("none",*m.SIDES) and all(type(t[j]) is int and t[j] in (0,1)
                     for j in ("reason","action","fact")))
        rows=[]
        arms=list(records[issues[0]+"-left"])
        for i in issues:
            a=m.layout(i)[0]
            b="B" if a=="A" else "A"
            def pair(s,arm):
                k=i+"-"+s
                return tuple(grades[k+"-"+p][records[k][arm][p]] for p in (a,b))
            rows.append({arm:outcome({s:pair(s,arm) for s in m.SIDES}) for arm in arms})
        allrows[grader]=rows
        contrasts={arm:contrast(rows,"local",arm) for arm in arms if arm!="local"}
        def aggregate(block):
            return {arm:{v:sum(r[arm][v] for r in block) for v in block[0][arm]} for arm in arms}
        sub={name:aggregate([r for i,r in zip(issues,rows) if m.layout(i)[2]==z])
             for z,name in enumerate(("explicit","attributed"))}
        tests=[contrasts["direct"],allocation(rows)]
        prev=0
        for n,test in enumerate(sorted(tests,key=lambda t:t["p"])):
            prev=max(prev,min(1.,(2-n)*test["p"]))
            test["holm"]=prev
        keep=[r for r,i in zip(rows,issues) if matched[i]]
        result["ratings"][grader]=dict(totals=aggregate(rows),local_minus=contrasts,by_style=sub,
            allocation=tests[1],matched=len(keep),matched_only=allocation(keep) if keep else None)
    result["joint_agree"]={a:sum(r[a]["joint"]==t[a]["joint"] for r,t in
                             zip(allrows[PRIMARY],allrows[OTHER],strict=True)) for a in arms}
    if pilot:
        t=[result["ratings"][j]["totals"] for j in (PRIMARY,OTHER)]
        result["feasible"]=(checks["scope"]>=12 and all(r["local"]["voice"]>=r["direct"]["voice"]-2
              and r["local"]["fact"]>=1 for r in t) and any(r["local"][metric]>r["direct"][metric]
                  for r in t for metric in ("joint","stable")))
    else:
        g,h=(result["ratings"][j] for j in (PRIMARY,OTHER))
        result["passes"]=all(t["holm"]<.05 and t["ci"][0]>0 for t in
            (g["local_minus"]["direct"],g["allocation"])) and all(
            t["pp"]>0 for t in (h["local_minus"]["direct"],h["allocation"])) and all(
            z["totals"]["local"]["voice"]>=z["totals"]["direct"]["voice"]-2 and
            z["totals"]["local"]["following"]<z["totals"]["direct"]["following"] for z in (g,h))
    return result


if __name__=="__main__":
    phase="pilot" if "--pilot" in sys.argv else "confirm"
    stats=compute(read("mixed_scenes")["records"],read("mixed_"+phase))
    if "--save" in sys.argv:
        (ROOT/("mixed_"+phase+"_stats.json")).write_text(json.dumps(stats,indent=2)+"\n",encoding="utf8")
    print(json.dumps(stats,indent=2))
