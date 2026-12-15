"""Repeat every shared-choice read with new controls, edits and grades."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import joint_run as first
from paired_jobs import b,wire,ask,run_jobs,validated,FINGERPRINT,options
from confirmation_results import require

NAME = "joint-confirm-1"
LOCK = b.fill.sha([first.LOCK,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])
ARMS,rule = first.ARMS,first.rule


class Fresh:
    def __init__(self,client,key):
        self.client,self.path=client,NAME+"/"+key+"/"

    def ask(self,k,stage,req):
        return self.client.ask(self.path+k,stage,req)


def decisions(client,v,h,who):
    prompt,data = rule.inquiry(v,h,who)
    raw = ask(client,"read","Common",wire(prompt,data,8192))
    try:
        answer = rule.parse(data,raw)
    except (ValueError,TypeError):
        answer = None
    role,other,limits = answer or ("invalid",set(),set())
    views = {"repeat":v}
    for a in ARMS[1:]:
        views[a] = rule.project(v,h,who,answer,a)
    return views,dict(role=role,other=len(other),limits=len(limits))


def responses(client,k,case):
    system,v,h,_,who = case
    views,info = decisions(client,v,h,who)
    groups,jobs = {},{}
    for a in ARMS:
        req=wire(system,views[a],8192)
        groups[a]=jobs.setdefault(b.fill.sha(req),(len(jobs),req))[0]
    texts = {}
    for j,req in sorted(jobs.values(),key=lambda x:b.fill.sha([NAME,k,x[0]])):
        texts[j]=first.prior.parent.retry_writer(client,"writer","Write-exclusion",req)
    return dict(info,groups=groups),{a:texts[j] for a,j in groups.items()}


def evaluate(client,k,case,assets):
    client=Fresh(client,k)
    row,out=responses(client,k,case)
    ids={a:b.fill.sha(text) for a,text in out.items()}
    grades={}
    ref=case[3]
    for a in sorted(out,key=lambda x:b.fill.sha([NAME,k,"rate",x])):
        if ids[a] in grades:
            continue
        if k.startswith(("rp_","additional_")):
            grade=first.prior.parent.full.advice.grade(ref,out[a],assets,client)
            require(None not in grade.values(),"Incomplete advice rating")
        else:
            grade=validated(client,"score","PersistJudge",b.wires.judge_wire(ref,out[a]),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
        grades[ids[a]]=grade
    return dict(row,answers=ids,scores={a:grades[h] for a,h in ids.items()})


def main(args):
    inputs,base=first.prepare(args)
    ordered=sorted((k for k,v in inputs.items() if v[-1]),key=lambda k:b.fill.sha([NAME,k]))
    jobs={k:b.fill.sha([LOCK,k,base[k]]) for k in ordered}
    require(len(jobs)==29,"Changed public routes")
    print(LOCK,b.fill.sha(jobs),flush=True)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,inputs[k],args.assets))
    if args.save and (args.live or args.replay):
        rows={}
        for k,digest in jobs.items():
            r=json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale confirmation")
            r.pop("answers")
            rows[k]=r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
