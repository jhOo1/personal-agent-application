"""Pure Python reconstruction of the matched note revision experiment."""
from pathlib import Path
from collections import Counter
from itertools import product
from random import Random
from hashlib import sha256
import json
import sys
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/"mixed_scenes.json").is_file() else HERE.parent
sys.path.insert(0,str(ROOT))
import mixed_policy as m
import note_policy as n

JUDGES=("glm-5.3-flash","deepseek-flash")


def require(ok):
    if not ok:
        raise ValueError("Broken edit pairing")


def read(name):
    return json.loads((ROOT/(name+".json")).read_bytes())


def rows(data):
    scenes=read("mixed_scenes")["records"]
    require(m.digest(scenes)==data["source"])
    ids=sorted(data["starts"])
    pilot=data["phase"]=="pilot"
    require(ids==[f"{i:02d}" for i in (range(8) if pilot else range(8,56))])
    require(set(data["drafts"])==set(ids))
    require(set(data["plans"])=={i+"-"+t for i,t in product(ids,n.VARIANTS)})
    texts=data["texts"]
    used=set()
    output={}
    for i in ids:
        x=scenes[i]
        a=m.layout(i)[0]
        b="B" if a=="A" else "A"
        start=data["starts"][i]
        require(start in m.SIDES)
        initial=m.check_join(json.dumps(data["drafts"][i]))
        for t in n.VARIANTS:
            k=i+"-"+t
            plan=data["plans"][k]
            q=n.job(i,x,start,initial,t)
            if not plan.get("invalid"):
                n.check(q,json.dumps(plan))
            else:
                require(all(plan[p]["issue"]=="" and plan[p]["kind"]=="voice" for p in m.POSITIONS))
            methods={}
            for arm,views in n.dispatch(q,plan).items():
                result={}
                calls=0
                for p,visible in views.items():
                    if visible is None:
                        result[p]=initial[p]
                    else:
                        j=f"{i}-{p}-"+m.digest(n.edit(q,p,visible))
                        used.add(j)
                        calls+=1
                        require(isinstance(texts[j],str) and texts[j].strip())
                        result[p]=n.result(texts[j],initial[p])
                methods[arm]=[result,calls]
            j=k+"-joined"
            used.add(j)
            methods["joined"]=[{p:n.result(texts[j][p],initial[p]) for p in m.POSITIONS},1]
            output[k]=dict(i=i,t=t,a=a,b=b,start=start,member=n.current(start,t),fact=n.revised(x,t)["fact"],
                           plan=plan,q=q,methods=methods)
    require(used==set(texts))
    return output


def basics(data):
    group=rows(data)
    res={}
    for t in n.VARIANTS:
        cases=[r for r in group.values() if r["t"]==t]
        summary=Counter()
        for r in cases:
            p,a,b=r["plan"],r["a"],r["b"]
            summary["issues"]+=1
            summary["invalid"]+=bool(p.get("invalid"))
            summary["roles"]+=p[a]["kind"]=="voice" and p[b]["kind"]=="independent"
            summary["span"]+=p["fact"]==r["fact"]
            summary["member"]+=bool(p[a]["issue"].strip())
            summary["practical"]+=bool(p[b]["issue"].strip())
            summary["skip_some"]+=r["methods"]["selective"][1]<2
            for arm,(z,cost) in r["methods"].items():
                summary[arm+"_quantity"]+=re.search(r"\d+",r["fact"]).group() in re.findall(r"\d+",z[b])
                summary[arm+"_calls"]+=cost
                summary[arm+"_kept"]+=sum(z[p]==r["q"]["draft"][p] for p in (a,b))
        res[t]=dict(summary)
    return res


def documents(data):
    groups={}
    for r in rows(data).values():
        i=r["i"]
        for p in m.POSITIONS:
            fact="-" if p==r["a"] else r["fact"]
            d=groups.setdefault((i,p,fact),set())
            for result,calls in r["methods"].values():
                d.add(result[p])
    return groups


def packets(data,model):
    scenes=read("mixed_scenes")["records"]
    tasks,aliases={},{}
    for (i,p,fact),docs in documents(data).items():
        x=scenes[i]
        label=i+"-"+p+"-"+m.digest(fact)[:8]
        texts=m.order(docs,model,label,"notes")
        for start in range(0,len(texts),6):
            key=label+"-"+str(start)
            sides=dict(zip("PQ",m.order(m.SIDES,model,key,"sides")),X="none")
            block=texts[start:start+6]
            tasks[key]=dict(request=m.task(i,x)["request"],paragraph=p,
                 positions={c:x[sides[c]] for c in "PQ"},texts=block)
            if fact!="-":
                tasks[key]["arrangement"]=fact
            aliases[key]=sides,[m.digest([i,p,fact,s]) for s in block]
    return tasks,aliases
