"""Confirmation on new questions. Stop before writing when the shared policy cannot change."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

import need_run as prior
import need_sample as sampler
import paired_tastes
import common_sample
from confirmation_results import require
from paired_jobs import b, options, run_jobs, local_client, FINGERPRINT

trial = prior.trial
NAME = "need-held-1"
BASE = NAME+"-draft"
SCREEN = NAME+"-screen"
LOCK = b.fill.sha([prior.LOCK, FINGERPRINT, *[sha256(Path(f).read_bytes().replace(
    b"\r\n",b"\n")).hexdigest() for f in (sampler.__file__, __file__)]])


def roster(archive):
    raw,_=sampler.sample(archive,None)
    require(len(raw)==364 and sampler.rank(raw)=="fdb982c273377ab0acec88ca5642aebd266728a6222fd9651a1e19014baf393d",
            "Changed sample")
    recs=common_sample.sample(archive)
    pairs,_=paired_tastes.prepare(archive)
    prior=list(recs.values()) + [case for group in pairs.values() for case in group]
    src=sampler.roster
    used=src.NearIndex({src.norm(item["text"]) for _,items,_ in prior for item in items})
    questions=src.NearIndex({src.norm(t["query"]) for t,_,_ in prior})
    cases={k:case for k,case in raw.items() if not questions.matches(src.norm(case[2]))
           and not used.matches(src.norm(case[3]))}
    print("held out",len(cases),sampler.rank(cases), "filtered at",
          sorted(raw[k][0]+1 for k in set(raw)-set(cases)),flush=True)
    require(len(cases)==361, "Check prior experiments")
    return cases


class Unchanged(Exception):
    """The caller never needs this candidate's answer to estimate a paired difference."""


class Reader:
    def __init__(self,client,key):
        self.client=client
        self.prefix=BASE+"/"+key+"/"
        self.order=None

    def ask(self,slot,stage,request):
        if stage!="IPE":
            require(self.order is not None,"Unexpected request before rank")
            if self.order[0]!="B":
                raise Unchanged
            require(stage=="Writer","Wrong withheld branch")
        raw=self.client.ask(self.prefix+slot,stage,request)
        if stage=="IPE":
            try:
                order=trial.core.parse_object(raw)["rankings"][0]["order"].strip().upper()
                self.order=order if sorted(order)==list("ABC") else None
            except (ValueError, KeyError, AttributeError, IndexError, TypeError):
                self.order=None
        return raw


def generate(client,key,case):
    _,_,q,text=case
    task,h=trial.assignment(q,text)
    require(task==dict(query=q,current_context="",facts=[]) and h==[dict(memory_id="M0",text=text)],
            "Unexpected public fields")
    c=Reader(client,key)
    try:
        answer,meta=trial.previous.prior.advice.control(c,key,task,h)
    except Unchanged:
        return c.order,None
    require(meta["action"]=="NATIVE_EMPTY" and c.order in ("BCA","BAC") and answer.strip(),
            "Not a withheld preference")
    return c.order,answer


def draft(client,key,case):
    order,answer=generate(client,key,case)
    return dict(order=order,answer=b.fill.sha(answer) if answer else None)


def read(path,k,digest):
    row=json.loads((path/(k+".json")).read_bytes())
    require(row.pop("policy")==FINGERPRINT and row.pop("input")==digest,"Inconsistent receipt")
    return row


def root(args):
    os.environ["TIKTOKEN_CACHE_DIR"]=str(args.root.resolve()/"token-cache")
    data=roster(args.assets/"rp.zip")
    jobs={k:b.fill.sha([LOCK,k,*v[2:]]) for k,v in data.items()}
    print(BASE,LOCK,b.fill.sha(jobs),flush=True)
    return data,jobs


def inputs(args):
    cases,first=root(args)
    cache=local_client(args.out)
    data={}
    for k,row in cases.items():
        prev=read(args.out/BASE,k,first[k])
        order,draft=generate(cache,k,row)
        require(order==prev["order"] and prev["answer"]==(b.fill.sha(draft) if draft else None),
                "Different initial draft")
        if draft:
            body=prior.gate.payload(*trial.assignment(*row[2:]),draft)
            data[k]=order,body
    jobs={k:b.fill.sha([LOCK,k,data[k][1]]) for k in data}
    print(SCREEN,len(jobs),b.fill.sha(jobs),flush=True)
    return cases,data,jobs


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("stage",choices=["draft","screen"])
    args=p.parse_args()
    if args.stage=="draft":
        cases,jobs=root(args)
        run_jobs(args,BASE,jobs,lambda c,k:draft(c,k,cases[k]))
    else:
        _,data,jobs=inputs(args)
        with patch.object(b.fill,"ACTIVE",prior.gate.MODEL):
            run_jobs(args,SCREEN,jobs,lambda c,k:prior.screen(c,SCREEN+"/"+k,data[k][1]))
