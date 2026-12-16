"""Pinned pilot and held-out tasks. Reuse only identical actions within one member and paragraph."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import brief_run as queue
import mixed_author
import mixed_policy as m
from paired_jobs import b, options, wire, validated
from confirmation_results import require
from soft_recovery import retry_writer

HERE=Path(__file__).parent
DATA="2bf9252b29c1dfcf5be397500cba2d4e2725e16e953b8896cf9c8f7a5d8b674e"
LOCK=m.digest([DATA,queue.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                  for f in (__file__,m.__file__)]])


def scenes(phase):
    source=json.loads((HERE/"mixed_scenes.json").read_bytes())
    require(source["version"]==mixed_author.LOCK and m.digest(source["records"])==DATA,"Frozen scenarios changed")
    return {k:x for k,x in source["records"].items() if (int(k)<8)==(phase=="pilot")}


def choices(body,plan):
    full=body["background"]
    fact=m.numeric(body)
    shown=dict.fromkeys(m.POSITIONS,full)
    use=m.projected(body,plan)
    return dict(direct=shown,whole=shown if any(use.values()) else dict.fromkeys(m.POSITIONS,""),
                fixed={"A":full,"B":fact},reverse={"B":full,"A":fact},
                facts=dict.fromkeys(m.POSITIONS,fact),simple=m.simple(body),local=use,
                numeric={p:full if plan[p]["kind"]=="voice" else fact for p in m.POSITIONS})


def main(args):
    name="mixed-note-1-"+args.phase
    data=scenes(args.phase)
    records={i+"-"+s:m.assignments(i,x,s) for i,x in data.items() for s in m.SIDES}
    def stage(part,model,inputs,fn):
        with patch.object(queue,"NAME",name),patch.object(queue,"LOCK",LOCK):
            return queue.stage(args,part,model,inputs,fn)

    def plan(c,k):
        req=wire(m.PLAN,records[k],8192)
        return dict(plan=validated(c,name+"/scope/"+k,"Plan",req,partial(m.check_plan,records[k])))

    plans=stage("scope",queue.WRITER,records,plan)
    if not plans or args.only=="scope":
        return
    work={}
    mappings={}
    for k,body in records.items():
        masks=choices(body,plans[k]["plan"])
        mapping=mappings[k]={}
        work[k+"-joined"]=body
        for p in m.POSITIONS:
            views={a:v[p] for a,v in masks.items()}
            for n,text in enumerate(sorted(set(views.values()))):
                key=f"{k}-{p}-{n}"
                work[key]=dict(body,background=text,paragraph=p)
                for a,t in views.items():
                    if text==t:
                        mapping.setdefault(a,{})[p]=key

    def edit(c,k):
        prefix=name+"/write/"+k
        if k.endswith("-joined"):
            return dict(answer=validated(c,prefix,"Joint",wire(m.JOIN,work[k],8192),m.check_join))
        answer=retry_writer(c,prefix,"Write-exclusion",wire(m.ONE,work[k],8192))
        require(isinstance(answer,str) and bool(answer.strip()),"Empty paragraph")
        return dict(answer=answer)
    raw=stage("write",queue.WRITER,work,edit)
    if args.only=="write":
        return
    texts={k:d["answer"] for k,d in raw.items()}
    out=dict(lock=LOCK,source=DATA,phase=args.phase,plans={k:d["plan"] for k,d in plans.items()},
             mappings=mappings,texts=texts,grades={})
    for model in queue.JUDGES:
        prompts,keys={},{}
        for k,policies in mappings.items():
            i=k.split("-")[0]
            x=data[i]
            for p in m.POSITIONS:
                label=k+"-"+p
                names=m.order({row[p] for row in policies.values()}|{k+"-joined"},name,model,label,"out")
                sides=dict(zip("PQ",m.order(m.SIDES,name,model,label,"side")),X="none")
                keys[label]=names,sides
                prompts[label]=dict(**m.task(i,x),paragraph=p,arrangement=x["fact"],
                        positions={code:x[sides[code]] for code in "PQ"},
                        paragraphs=[texts[j][p] if j.endswith("-joined") else texts[j] for j in names])

        def grade(c,k):
            names,sides=keys[k]
            req=wire(m.JUDGE,prompts[k],8192)
            ratings=validated(c,name+"/judge/"+model+"/"+k,"Grade",req,partial(m.ratings,len(names)))
            return dict(items={j:dict(side=sides[d["side"]],**{f:d[f] for f in ("reason","action","fact")})
                               for d,j in zip(ratings,names,strict=True)})
        results=stage("score-"+model,model,prompts,grade)
        out["grades"][model]={k:v["items"] for k,v in results.items()}
    print("Report",m.digest(out),flush=True)
    if args.replay and args.save:
        b.fill.save(args.save,out)


if __name__=="__main__":
    parser=options(ArgumentParser(description=__doc__))
    parser.add_argument("phase",choices=("pilot","confirm"))
    parser.add_argument("--only",choices=("scope","write"))
    parser.add_argument("--save",type=Path)
    main(parser.parse_args())
