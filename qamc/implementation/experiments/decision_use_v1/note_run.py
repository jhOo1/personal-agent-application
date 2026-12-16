"""Draft-conditioned edits. Reuse identical paragraph packets within an issue."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from functools import partial
from unittest.mock import patch
import json
import mixed_run as r
import mixed_policy as m
import note_policy as n
import revision_inputs as source

HERE=Path(__file__).parent
LOCK=m.digest([source.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                              for f in (__file__,n.__file__)]])
Dispatch=r.b.Dispatch


def read(file):
    return json.loads((HERE/(file+".json")).read_bytes())


def inputs(phase):
    scenes=r.scenes(phase)
    if phase=="pilot":
        out=read("mixed_pilot")
        r.require(m.digest(out)=="991c903265431d52fce1b099419ea8c04734eb537e6bdcd197a087b728c39ff7","Wrong pilot")
        starts={i:m.SIDES[int(i)%2] for i in scenes}
        drafts={i:out["texts"][i+"-"+s+"-joined"] for i,s in starts.items()}
    else:
        out=read("revision_inputs")
        r.require(out["source"]==source.LOCK and set(out["notes"])==set(scenes),"Missing draft")
        starts={i:source.initial(i) for i in scenes}
        drafts=out["notes"]
    return scenes,starts,drafts


def build(scenes,starts,drafts):
    return {i+"-"+t:n.job(i,x,starts[i],drafts[i],t) for i,x in scenes.items() for t in n.VARIANTS}


def editing(records,plans):
    jobs,ref={},{}
    for k,q in records.items():
        i=k.split("-")[0]
        ref[k]={}
        jobs[k+"-joined"]=q
        for a,d in n.dispatch(q,plans[k]).items():
            ref[k][a]={}
            for p,value in d.items():
                key=None
                if value is not None:
                    body=n.edit(q,p,value)
                    key=f"{i}-{p}-"+m.digest(body)
                    jobs[key]=body
                ref[k][a][p]=key
    return jobs,ref


def main(args):
    scenes,starts,drafts=inputs(args.phase)
    records=build(scenes,starts,drafts)
    name="revise-one-note-1-"+args.phase
    def stage(part,model,data,fn):
        with patch.object(r.queue,"NAME",name),patch.object(r.queue,"LOCK",LOCK):
            return r.queue.stage(args,part,model,data,fn)
    def review(c,k):
        req=r.wire(n.READ,records[k],8192)
        plan=r.validated(c,name+"/plan/"+k,"Plan",req,partial(n.check,records[k]))
        return dict(plan=plan)
    raw=stage("plan",r.queue.WRITER,records,review)
    if not raw or args.only=="plan":
        return
    plans={k:v["plan"] for k,v in raw.items()}
    work,ref=editing(records,plans)

    def write(c,k):
        prefix=name+"/edit/"+k
        if k.endswith("-joined"):
            ans=r.validated(c,prefix,"Joint",r.wire(n.WHOLE,work[k],8192),m.check_join)
        else:
            ans=r.retry_writer(c,prefix,"Write-exclusion",r.wire(n.SINGLE,work[k],8192))
            r.require(bool(ans.strip()),"Empty output")
        return dict(answer=ans)

    texts=stage("edit",r.queue.WRITER,work,write)
    if args.replay and args.save:
        r.b.fill.save(args.save,dict(lock=LOCK,source=r.DATA,phase=args.phase,drafts=drafts,
                     starts=starts,plans=plans,texts={k:v["answer"] for k,v in texts.items()}))


class Shared(Dispatch):
    def load_stage(self,name,workers):
        return super().load_stage(name,48)


def execute(args,fn):
    shared=None
    def factory(folder,*,rpm,per_key):
        nonlocal shared
        if shared is None:
            shared=Shared(folder,rpm=rpm,per_key=per_key)
        return shared
    with patch.object(r.b,"Dispatch",factory):
        fn(args)


if __name__=="__main__":
    p=r.options(ArgumentParser(description=__doc__))
    p.add_argument("phase",choices=("pilot","confirm"))
    p.add_argument("--only",choices=("plan",))
    p.add_argument("--save",type=Path)
    execute(p.parse_args(),main)
