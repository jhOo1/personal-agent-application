"""Recover changed answers and all sibling draws, then get one grade per distinct text."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import authority
import unified
import revision_archive as archive
import bound_check_run as trial
import bound_check_results as results
from veto_resume import canonical
from support_results import load
from confirmation_results import require
from paired_jobs import b,local_client,run_jobs,options,validated,FINGERPRINT

NAME = "bound-grade-1"
JUDGES = ("glm-5.3-flash","deepseek-flash")
LOCK = b.fill.sha([trial.LOCK,JUDGES,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                      for f in (canonical.__code__.co_filename,__file__)]])


def prepare(args):
    require(b.fill.ACTIVE=="qwen3.8-flash-next","Wrong writer")
    data=load("bound_check")
    t,_,_,original,_=results.reconstruct(data)
    cases,answers,jobs=trial.prepare(args)
    cache=local_client(args.out)
    require(cache.api is None,"No generation")
    stored={}
    for k,digest in jobs.items():
        r=json.loads((args.out/trial.NAME/(k+".json")).read_bytes())
        a=r.pop("answers")
        require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT and r==data["rows"][k],
                "Inconsistent grade archive")
        if len(set(r["groups"].values()))>1:
            i,j=map(int,k.split("-"))
            info,texts=trial.deliveries(cache,k,cases[k],answers[k][0])
            require({arm:b.fill.sha(v) for arm,v in texts.items()}==a and info==r["info"],
                    "Revision outputs differ")
            stored[k]=cases[k][4],texts
    affected={int(k.split("-")[0]) for k in stored}
    roster={k.rsplit("/",1)[-1]:(k,task,h,ref) for k,task,h,ref in
            authority.assignments(args.root,args.assets) if not k.startswith("rp/")}
    source=archive.origins()
    for i in affected:
        for j,rating in enumerate(original["draft"][i]):
            k=f"{i:03d}-{j}"
            if k in stored:
                continue
            if k in answers:
                text,grade=answers[k]
                ref=cases[k][4]
            else:
                slot,task,h,ref=roster[k]
                system,v=unified.general(cache,slot,task,h)
                text,grade=archive.retrieve(cache,args.out,k,(system,v,h,None,ref),source[k])
            require(grade==rating,"Missing or incorrect sibling")
            stored[k]=ref,dict.fromkeys(trial.ARMS,text)
    require(len(stored)==sum(len(original["draft"][i]) for i in affected),"Missing draw")
    print(LOCK,len(affected),len(stored),sum(len(set(a.values())) for _,a in stored.values()),flush=True)
    return stored


def score(client,slot,ref,answer):
    raw=[]
    def parse(text):
        return b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,text))
    def attempt(text):
        raw.append(text)
        return parse(text)
    try:
        return validated(client,slot,"PersistJudge",b.wires.judge_wire(ref,answer),attempt),False
    except ValueError as exc:
        if str(exc)!="Invalid PersistJudge after 3 attempts" or len(raw)!=3:
            raise
    for text in raw:
        try:
            return parse(canonical(text)),True
        except (KeyError,TypeError,ValueError):
            continue
    raise ValueError("No valid grade")


def judge(c,phase,k,record):
    ref,texts=record
    unique=sorted(set(texts.values()),key=lambda x:b.fill.sha([phase,k,x]))
    scores={text:score(c,phase+"/"+k,ref,text) for text in unique}
    return dict(scores={a:scores[text][0] for a,text in texts.items()},
                repaired=sum(v[1] for v in scores.values()))


def main(args):
    records=prepare(args)
    saved={}
    for grader in JUDGES:
        phase=NAME+"-"+grader
        jobs={k:b.fill.sha([LOCK,grader,k,records[k]]) for k in sorted(records,key=lambda k:b.fill.sha([phase,k]))}
        print(phase,b.fill.sha(jobs),flush=True)
        with patch.object(b.fill,"ACTIVE",grader):
            run_jobs(args,phase,jobs,lambda c,k:judge(c,phase,k,records[k]))
        if args.live or args.replay:
            rows={}
            for k,digest in jobs.items():
                r=json.loads((args.out/phase/(k+".json")).read_bytes())
                require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale extra grade")
                rows[k]=r
            saved[grader]=rows
    if args.save and saved:
        b.fill.save(args.save,dict(version=LOCK,judges=saved))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
