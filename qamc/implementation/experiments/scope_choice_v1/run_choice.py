"""Scope-change pairs, four shuffled choices, no model judging."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from paired_advice_v1.run import (Transport, BASE, WRITE, WRITER, args_for, digest, entry_render,
                                    patch, exclusion_policy, run_path)

NAMES="ABCD"
ASKS=[
    "帮我选出符合使用条件的最低价方案。",
    "考虑我这次的使用条件，哪个符合需求又最省钱？",
    "按实际用途，推荐可用方案中花费最少的一个。",
    "在所有满足这次使用要求的方案中我想花最少的钱。"
]


def cases():
    raw=json.loads((HERE/"cases.json").read_bytes())
    assert len(raw)==16
    for i,(q,x,y,req,off,on,perk,a,b) in enumerate(raw):
        order=sorted(range(4),key=lambda n:digest(["options",i,n]))
        price=13+int(digest(["price",i])[:2],16)
        costs=[price,price+19,price+8,price+33]
        options=[f"{label}. {costs[n]}元，{(off,on)[n//2]}，{(a,b)[n%2]}" for label,n in zip(NAMES,order)]
        question=q+"。"+ASKS[i%4]+"各项其他条件相同。只输出一个选项字母，不写解释。\n"+"\n".join(options)
        for active,target in ((True,x),(False,y)):
            items=["用户表示："+target+req+"。","用户表示："+perk+"。"]
            if i%2:
                items.reverse()
            yield (i,active), (question,items,order)


def choose(answer):
    if not answer:
        return None
    m=re.fullmatch(r"[\s*‘’“”《》()\[\]（）\x60'\"_]*([ABCDabcd])[\s*‘’“”《》.。!！()\[\]（）\x60'\"_]*",answer)
    return m[1].upper() if m else None


def record(answer,order):
    letter=choose(answer)
    return dict(letter=letter,choice=order[NAMES.index(letter)] if letter else None,
                sha256=digest(answer) if answer else None)


def run(directory,phase,offline=False):
    data=dict(cases())
    if phase=="pilot":
        data={k:v for k,v in data.items() if k[0]<4}
    else:
        first=json.loads((directory/"pilot.json").read_bytes())
        assert len(first)==8 and sum(bool(r["qamc"]["sha256"]) for r in first)>=7
    api=Transport(directory,offline)

    def trial(key):
        q,items,order=data[key]
        task={"query":q,"current_context":"","facts":[]}
        sources=[{"memory_id":f"M{j}","text":x} for j,x in enumerate(items)]
        stages=[]
        def call(stage,wire):
            stages.append(stage)
            ans=api.wire(wire)
            return {"status":"OK" if ans else "REQUEST_FAILED","answer":ans}
        resp=entry_render.generate(task,sources,call)
        return dict(**record(resp.get("answer"),order), action=resp["action"],stages=stages)

    def plain(key):
        q,items,order=data[key]
        return {a:record(api.call(args_for(WRITER,WRITE,{"问题":q,"历史":v})),order)
                for a,v in [("empty",[]),("full",items)]}

    keys=sorted(data,key=digest)
    with ThreadPoolExecutor(max_workers=10) as pool:
        main=dict(zip(keys,pool.map(trial,keys)))
        print("system responses",sum(bool(r["sha256"]) for r in main.values()),len(keys),flush=True)
        with run_path(str(BASE/"final_admission_ablation_v1/trial.py"))["bypass"](), patch.object(
                exclusion_policy,"exclusion_writer",lambda wire,ipe,mle:wire):
            double=dict(zip(keys,pool.map(trial,keys)))
        controls=dict(zip(keys,pool.map(plain,keys)))
    rows=[dict(item=k[0],active=k[1],order=data[k][2],qamc=main[k],double=double[k],**controls[k]) for k in data]
    if phase=="full":
        assert first==rows[:8]
    out=directory/(phase+".json")
    if out.exists():
        assert json.loads(out.read_bytes())==rows
    else:
        out.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    print("saved",len(rows),api.client.request_counts if api.client else "offline")


def analyze(path):
    records=json.loads(path.read_bytes())
    data=dict(cases())
    assert len(records)==32
    for r in records:
        assert r["order"]==data[r["item"],r["active"]][2]
        for arm in ("empty","full","qamc","double"):
            c=r[arm]
            assert c["choice"]==(r["order"][NAMES.index(c["letter"])] if c["letter"] else None)
    for arm in ("empty","full","qamc","double"):
        a=[r[arm]["choice"] for r in records if r["active"]]
        b=[r[arm]["choice"] for r in records if not r["active"]]
        assert len(a)==len(b)==16
        if arm=="empty":
            assert a==b
        print(arm,"active",a.count(2),"inactive",b.count(0),"both",sum(x==2 and y==0 for x,y in zip(a,b)),
              "violations",sum(x in (0,1) for x in a),"perk",sum(x in (1,3) for x in a+b),
              "invalid",(a+b).count(None),"pairs",dict(Counter(zip(a,b))))
    print("routes",Counter(r["qamc"]["stages"][0] for r in records))
    for arm in ("qamc","double"):
        opened=lambda r:r[arm]["action"] in ("NATIVE_OPEN","SPECIALIST_COMPACT")
        hits, both=0,0
        for item in range(16):
            rs=[r for r in records if r["item"]==item]
            assert [r["active"] for r in rs]==[True,False]
            checks=[opened(r)==r["active"] for r in rs]
            hits+=sum(checks)
            both+=all(checks)
        print(arm,"access agrees",hits,"paired",both,"cold calls",sum(len(r[arm]["stages"]) for r in records))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("phase",choices=["pilot","full","scores","check"])
    p.add_argument("--offline",action="store_true")
    a=p.parse_args()
    if a.phase=="scores":
        analyze(a.directory)
    elif a.phase=="check":
        assert len(dict(cases()))==32
        assert [choose(t) for t in ("A.","**B**","C。","d","A B","Bright",None)]==["A","B","C","D",None,None,None]
        print("cases and parser OK")
    else:
        run(**vars(a))
