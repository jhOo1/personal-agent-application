"""Blind independent ratings of distinct fixed synthetic paragraphs."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from functools import partial
from unittest.mock import patch
import sys
import note_run as run
sys.path.insert(0,str(Path(__file__).parent/"study"))
import note_results as analysis

LOCK=run.m.digest([run.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                       for f in (__file__,analysis.__file__)]])


def main(args):
    name="revise-one-note-1-"+args.phase
    data=run.read("note_resume_"+args.phase)
    run.r.require(data["lock"]==run.LOCK and data["phase"]==args.phase,"Stale edits")
    report=dict(lock=LOCK,source=run.m.digest(data),grades={})
    for model in analysis.JUDGES:
        tasks,aliases=analysis.packets(data,model)
        def grade(c,k):
            req=run.r.wire(run.n.RATE,tasks[k],8192)
            if model==analysis.JUDGES[0]:
                req.update(thinking={"type":"disabled"})
            sides,labels=aliases[k]
            prefix=name+"/grade/"+model+"/"+k
            raw=run.r.validated(c,prefix,"Grade",req,partial(run.n.rate,len(labels)))
            return dict(grades={j:[sides[x["side"]],x["faithful"]] for j,x in zip(labels,raw,strict=True)})
        with patch.object(run.r.queue,"LOCK",LOCK),patch.object(run.r.queue,"NAME",name):
            results=run.r.queue.stage(args,"rate-"+model,model,tasks,grade)
        if results:
            report["grades"][model]={i:v for d in results.values() for i,v in d["grades"].items()}
            run.r.require(len(report["grades"][model])==sum(len(v[1]) for v in aliases.values()),"Lost grades")
    if args.replay and args.save:
        run.r.b.fill.save(args.save,report)


if __name__=="__main__":
    p=run.r.options(ArgumentParser(description=__doc__))
    p.add_argument("phase",choices=("pilot","confirm"))
    p.add_argument("--save",type=Path)
    run.execute(p.parse_args(),main)
