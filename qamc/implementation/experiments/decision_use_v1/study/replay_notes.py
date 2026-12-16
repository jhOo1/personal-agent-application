"""Reconstruct paragraph edits and paired estimates without network access. Python 3.10+."""
from collections import Counter
from pathlib import Path
from random import Random
import json
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import note_results as calc
from note_results import read,require,n,m,JUDGES

ONE=("view","fact")
CONTROLS=("full","joined","rule","local","review_full","swapped","untouched")


def stats(ds,denominator):
    # Independent signs across entire topics, including all four current states.
    N=len(ds)
    dist={0:1}
    for x in ds:
        new=Counter()
        for y,z in dist.items():
            new[y+x]+=z
            new[y-x]+=z
        dist=new
    p=sum(v for k,v in dist.items() if abs(k)>=abs(sum(ds)))/2**N
    rng=Random(52149)
    boots=sorted(sum(rng.choices(ds,k=N)) for _ in range(10000))
    return dict(net=sum(ds),pp=round(100*sum(ds)/denominator,3),
                ci=[round(100*boots[j]/denominator,3) for j in (250,9750)],p=p)


def contrast(trials,f,arm,states):
    delta=Counter()
    wins=losses=0
    for k,d in trials.items():
        i,t=k.split("-")
        if t not in states:
            continue
        v=d["selective"][f]-d[arm][f]
        wins+=int(v>0)
        losses+=int(v<0)
        delta[i]+=v
    return dict(wins=wins,losses=losses,**stats([delta[i] for i in sorted(delta)],len(delta)*len(states)))


def total(trials):
    keys=list(trials)
    return {a:dict(sum((Counter(trials[k][a]) for k in keys),Counter()))
            for a in trials[keys[0]]}


def apply_review(r):
    """Cross the existing revision plan with the existing whole-note proposals."""
    for z in r.values():
        proposed=z["methods"]["joined"][0]
        initial=z["q"]["draft"]
        z["methods"]["masked"]=[{
            p:proposed[p] if z["plan"][p]["issue"].strip() else initial[p]
            for p in m.POSITIONS},1]
    return r


def checks(d,followup=False):
    r=calc.rows(d)
    if followup:
        apply_review(r)
    output={}
    for k,z in r.items():
        v,b,t=z["a"],z["b"],z["t"]
        want={p for p,on in ((v,t in ("view","both")),(b,t in ("fact","both"))) if on}
        initial=z["q"]["draft"]
        qty=re.search(r"\d+",z["fact"]).group()
        q=output[k]={}
        for a,(y,calls) in z["methods"].items():
            changed={p for p in (v,b) if y[p]!=initial[p]}
            q[a]=dict(target=int(changed==want and t in ONE),exact=int(changed==want),
                      extra=len(changed-want),missed=len(want-changed),calls=calls,
                      single_extra=int(t in ONE and bool(changed-want)),
                      quantity=int(t in ("both","fact") and qty in re.findall(r"\d+",y[b])))
    tests={a:contrast(output,"target",a,ONE) for a in CONTROLS}
    previous=0
    for rank,a in enumerate(sorted(("joined","full"),key=lambda t:tests[t]["p"])):
        previous=max(previous,min(1.,(2-rank)*tests[a]["p"]))
        tests[a]["holm"]=previous
    basics=calc.basics(d)
    targets=0
    for k,z in r.items():
        t,p=z["t"],z["plan"]
        if t in ONE:
            a=z["a" if t=="view" else "b"]
            targets+=int(bool(p[a]["issue"].strip()) and
                         sum(bool(p[w]["issue"].strip()) for w in m.POSITIONS)==1)
    counts=total(output)
    for a in counts:
        counts[a]["all_four"]=sum(all(output[i+"-"+t][a]["exact"] for t in n.VARIANTS) for i in d["drafts"])
    return dict(issues=len(d["drafts"]),plans=len(r),physical_edits=len(d["texts"]),
                action_targets=targets,totals=counts,per_state=basics,selective_minus=tests)


def switch_position(rows,grades):
    """Descriptive check at the same revised quantity and the same practical action."""
    arms=("review_full","selective")
    changes={a:[] for a in arms}
    switches={j:{a:[] for a in arms} for j in JUDGES}
    count=0
    for z in rows.values():
        if z["t"]!="fact":
            continue
        i,b=z["i"],z["b"]
        pair=(z,rows[i+"-both"])
        require(pair[1]["member"]!=z["member"])
        require(all(v["b"]==b and v["fact"]==z["fact"] and
                    v["q"]["request"]==z["q"]["request"] and v["q"]["draft"]==z["q"]["draft"]
                    and v["plan"][b]["issue"].strip() for v in pair))
        count+=1
        for arm in arms:
            packets=[n.edit(v["q"],b,n.dispatch(v["q"],v["plan"])[arm][b]) for v in pair]
            require((packets[0]==packets[1])==(arm=="selective"))
            texts=[v["methods"][arm][0][b] for v in pair]
            if texts[0]!=texts[1]:
                changes[arm].append(i)
            for j,labels in grades["grades"].items():
                side=[labels[m.digest([i,b,z["fact"],s])][0] for s in texts]
                if all(x==v["member"] for x,v in zip(side,pair,strict=True)):
                    switches[j][arm].append(i)
    return dict(pairs=count,changed=changes,follows_both=switches)


def evaluate(d,grades,followup=False):
    require(grades["source"]==m.digest(d) and set(grades["grades"])==set(JUDGES))
    r=calc.rows(d)
    result=checks(d,followup)
    if followup:
        apply_review(r)
        result["switch"]=switch_position(r,grades)
    result["ratings"]={}
    rated={}
    for judge,labels in grades["grades"].items():
        _,keys=calc.packets(d,judge)
        require(set(labels)=={i for _,group in keys.values() for i in group})
        require(all(side in ("left","right","none") and type(q) is int and q in (0,1)
                    for side,q in labels.values()))
        output=rated[judge]={}
        for k,z in r.items():
            i,t,v,b=z["i"],z["t"],z["a"],z["b"]
            initial=z["q"]["draft"]
            prev=r[i+"-same"]
            def hit(z,p,y):
                fact="-" if p==v else z["fact"]
                side,quality=labels[m.digest([i,p,fact,y[p]])]
                return int(quality and (p!=v or side==z["member"]))
            q=output[k]={}
            for arm,(y,_) in z["methods"].items():
                personal,public=hit(z,v,y),hit(z,b,y)
                one=t in ONE
                target,other=(v,b) if t=="view" else (b,v)
                good=one and hit(prev,other,initial)
                incorrect=one and not hit(z,target,initial)
                q[arm]=dict(joint=personal*public,voice=personal,practical=public,
                    target=int(one and hit(z,target,y)),correctable=int(incorrect),
                    corrected=int(incorrect and hit(z,target,y)),previous=int(good),
                    retained=int(good and hit(z,other,y)),single=int(one and personal and public),
                    intact=int(one and personal and public and y[other]==initial[other]))
        counts=total(output)
        for arm in counts:
            counts[arm]["all_four"]=sum(all(output[i+"-"+t][arm]["joint"] for t in n.VARIANTS) for i in d["drafts"])
        tests={a:contrast(output,"joint",a,n.VARIANTS) for a in CONTROLS}
        kept={a:contrast(output,"intact",a,ONE) for a in CONTROLS}
        result["ratings"][judge]=dict(unique=len(labels),totals=counts,quality=tests,intact=kept)
    result["agree"]={a:sum(rated[JUDGES[0]][k][a]["joint"]==rated[JUDGES[1]][k][a]["joint"] for k in r)
                     for a in counts}
    if d["phase"]=="confirm":
        rule=all(test["net"]>=5 and test["ci"][0]>0 and test["holm"]<.05
                 for a,test in result["selective_minus"].items() if a in ("full","joined"))
        result["superior_localization"]=rule and all(
            g["totals"]["selective"][f]>=g["totals"][a][f]-2 for a in ("full","joined")
            for f in ("target","retained") for g in result["ratings"].values())
        result["descriptive"]=result["totals"]["selective"]["target"]>=80 and all(
            g["quality"]["swapped"]["net"]>0 for g in result["ratings"].values())
    return result


if __name__=="__main__":
    phase="pilot" if "--pilot" in sys.argv else "confirm"
    data=read("note_resume_"+phase)
    followup="--followup" in sys.argv
    out=checks(data,followup) if "--actions" in sys.argv else evaluate(data,read("note_grade_"+phase),followup)
    if "--save" in sys.argv:
        require("--actions" not in sys.argv and not followup)
        (calc.ROOT/("note_stats_"+phase+".json")).write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    print(json.dumps(out,indent=2))
