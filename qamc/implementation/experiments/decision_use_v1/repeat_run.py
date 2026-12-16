"""Independent second draw and fresh four-way blinded comparisons."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import note_run as a
from study import note_repeat as test

NAME="revised-note-second-draw-v1"
LOCK=a.m.digest([a.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                            for f in (__file__,test.__file__)]])


def run(args):
    source=a.read("note_resume_confirm")
    a.r.require(source["lock"]==a.LOCK,"Unexpected revision data")
    jobs=test.assemble(source)
    shared=None
    def dispatch(folder,*,rpm,per_key):
        nonlocal shared
        if shared is None:
            shared=a.Shared(folder,rpm=18,per_key=15)
        return shared
    def stage(k,model,q,call):
        with patch.object(a.r.queue,"NAME",NAME),patch.object(a.r.queue,"LOCK",LOCK), \
             patch.object(a.r.b,"Dispatch",dispatch):
            return a.r.queue.stage(args,k,model,q,call)
    def repeat(c,i):
        wire=a.r.wire(a.n.SINGLE,jobs[i]["input"],8192)
        ans=a.r.retry_writer(c,NAME+"/edit/"+i,"Write-exclusion",wire)
        test.require(bool(ans.strip()))
        return dict(utterance=ans)
    outputs=stage("write",a.r.queue.WRITER,jobs,repeat)
    if not outputs:
        return
    draws={i:v["utterance"] for i,v in outputs.items()}
    report=dict(source=a.m.digest(source),draws=draws,grades={})
    for model in test.JUDGES:
        items,_=test.packets(jobs,draws,model)
        def judge(c,i):
            q=items[i]
            req=a.r.wire(a.n.RATE,q,24576 if model==test.JUDGES[0] else 8192)
            parse=partial(a.n.rate,len(q["texts"]))
            raw=a.r.validated(c,NAME+"/grade/"+model+"/"+i,"Grade",req,parse)
            return dict(labels=[[x["side"],x["faithful"]] for x in raw])
        result=stage("rate-"+model,model,items,judge)
        report["grades"][model]={i:v["labels"] for i,v in result.items()}
    if args.replay and args.save:
        print(test.report(source,report))
        a.r.b.fill.save(args.save,report)


if __name__=="__main__":
    p=a.r.options(ArgumentParser(description=__doc__))
    p.add_argument("--save",type=Path)
    run(p.parse_args())
