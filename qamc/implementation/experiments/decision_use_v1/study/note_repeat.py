"""Offline reconstruction of independent draws on practical paragraphs."""
from collections import Counter
from math import comb
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from note_results import m,n,rows,require,read,JUDGES


def assemble(d):
    records=rows(d)
    jobs={}
    for i in sorted(d["starts"]):
        p=records[i+"-fact"]["b"]
        cases=[records[i+"-"+t] for t in ("fact","both")]
        views=[z["member"] for z in cases]
        require(set(views)==set(m.SIDES))
        payloads=[]
        for z in cases:
            require(bool(z["plan"][p]["issue"].strip()))
            a=n.dispatch(z["q"],z["plan"])["selective"][p]
            require(a==z["fact"]==cases[0]["fact"])
            payloads.append(n.edit(z["q"],p,a))
        require(payloads[0]==payloads[1])
        jobs[i]=dict(input=payloads[1],views=views,full=[z["methods"]["review_full"][0][p]
                     for z in cases],scoped=cases[0]["methods"]["selective"][0][p])
    require(len(jobs)==48)
    return jobs


def packets(jobs,draws,judge):
    scenes=read("mixed_scenes")["records"]
    inputs,keys={},{}
    require(set(jobs)==set(draws))
    for i,r in jobs.items():
        q=r["input"]
        extra=n.result(draws[i],q["draft"])
        texts=r["full"]+[r["scoped"],extra]
        unique=m.order(set(texts),judge,i,"repeat")
        sides=dict(zip("PQ",m.order(m.SIDES,judge,i,"repeat-sides")),X="none")
        inputs[i]=dict(request=q["request"],paragraph=q["paragraph"],
                    positions={v:scenes[i][sides[v]] for v in "PQ"},texts=unique,arrangement=q["record"])
        keys[i]=(sides,[unique.index(s) for s in texts],texts)
    return inputs,keys


def report(d,ledger):
    require(ledger["source"]==m.digest(d) and set(ledger["grades"])==set(JUDGES))
    jobs=assemble(d)
    result={}
    for judge,ratings in ledger["grades"].items():
        inputs,keys=packets(jobs,ledger["draws"],judge)
        require(set(ratings)==set(jobs))
        counts={"full":Counter(),"scoped":Counter()}
        follow={}
        for i,r in jobs.items():
            obs=ratings[i]
            require(len(obs)==len(inputs[i]["texts"]) and
                    all(a in ("P","Q","X") and b in (0,1) for a,b in obs))
            sides,idx,texts=keys[i]
            for arm,j in (("full",0),("scoped",2)):
                u,v=[obs[k] for k in idx[j:j+2]]
                choice=[sides[u[0]],sides[v[0]]]
                outcome=dict(text=int(texts[j]!=texts[j+1]),switch=int(choice[0]!=choice[1]),
                    follows=int(choice==r["views"]),opposite=int(choice==r["views"][::-1]),
                    adequate=u[1]*v[1])
                counts[arm].update(outcome)
                follow[i,arm]=outcome["follows"]
        gain=sum(follow[i,"full"]>follow[i,"scoped"] for i in jobs)
        loss=sum(follow[i,"full"]<follow[i,"scoped"] for i in jobs)
        k=gain+loss
        p=min(1,2*sum(comb(k,i) for i in range(min(gain,loss)+1))/2**k)
        result[judge]=dict(**counts,n=len(jobs),full_only=gain,scoped_only=loss,p=p)
    return result


if __name__=="__main__":
    import json
    print(json.dumps(report(read("note_resume_confirm"),read("repeat_grades")),indent=2))
