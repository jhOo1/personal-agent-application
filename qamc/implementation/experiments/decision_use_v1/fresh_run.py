"""Prospective interleaved candidate writes on the new, frozen prompt families."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import os

from confirmation_results import require
import fresh_rank as r
import profile_pairs as m
from paired_jobs import run_jobs, local_client, options

t=m.trial
fill=m.fill
NAME="fresh-selection-1"
LOCK=fill.sha([r.p.file_hash(__file__),m.LOCK,r.p.file_hash(r.__file__)])
RANK="008ee45df95654aa6390613df0f942a57106b4ff0921ee3b90816432863c7565"


def panel(args):
    data=r.scenes()
    assignments=r.jobs(data)
    require(fill.sha(assignments)==RANK,"Different rank roster")
    obs=m.read_all(args,r.NAME,assignments)
    cache=local_client(args.out)
    ranks={}
    for k,v in data.items():
        if k in obs:
            require(obs[k]==r.rank(cache,k,v),"Role replay failed")
            ranks[k]=obs[k]["order"]
        else:
            ranks[k]=None
    topics={data[k][0] for k in data if ranks[k]=="BCA"}
    rows={k:v for k,v in data.items() if v[0] in topics and ranks[k] in ("BCA","BAC")}
    mixed={v[0] for k,v in rows.items() if ranks[k]=="BAC"}
    print("Selected questions",len(topics),"mixed",len(mixed),"candidates",len(rows),
          "selection",sum(ranks[k]=="BCA" for k in rows),flush=True)
    return data,ranks,rows


class Base:
    def __init__(self,cache,k):
        self.cache=cache
        self.k=k

    def ask(self,slot,stage,req):
        if stage=="IPE":
            return self.cache.ask(r.NAME+"/"+self.k+"/"+slot,stage,req)
        require(stage=="Writer","Expected a withheld profile")
        raise Initial(req)


class Initial(Exception):
    pass


def requests(cache,k,row):
    task,mem=t.assignment(*row[2:])
    direct=m.direct_requests(task,mem)["direct_decisive"]
    try:
        t.previous.prior.advice.control(Base(cache,k),k,task,mem)
    except Initial as e:
        return e.args[0],direct
    raise ValueError("Missing draft")


def schedule(args,name,payload,fn):
    name=NAME+"-"+name
    jobs={k:fill.sha([LOCK,name,k,payload[k]]) for k in sorted(payload,key=lambda k:fill.sha([name,k]))}
    if not jobs:
        return {}
    run_jobs(args,name,jobs,fn)
    if args.replay or args.live:
        return m.read_all(args,name,jobs)


def write(client,key,inputs):
    stage,req=inputs[key]
    text=t.retry_writer(client,NAME+"/write/"+key,stage,req)
    require(bool(text.strip()),"Empty draft")
    return text


def linked(client,k,row):
    # Same compiler and terminal action as the original verified single-record path.
    reqs,_=m.linked.candidates(t.Trial(client,NAME),k,*t.assignment(*row[2:]),None)
    if "existing" in reqs:
        ans=t.retry_writer(client,NAME+"/linked/"+k,"Write-exclusion",reqs["existing"])
        require(bool(ans.strip()),"Empty linked response")
        return ans
    return None


def run(args):
    os.environ["TIKTOKEN_CACHE_DIR"]=str(args.root/"token-cache")
    require(fill.ACTIVE==m.JUDGES["qwen"],"Writer drift")
    data,ranks,rows=panel(args)
    cache=local_client(args.out)
    inputs,keys={},{}
    for k,v in rows.items():
        base,req=requests(cache,k,v)
        keys[k]={"base":"base-"+fill.sha(base)[:16],"direct":"direct-"+k}
        # Reuse one no-history draft for byte-identical requests only.
        for a,stage,wire in (("base","Writer",base),("direct","Write-exclusion",req)):
            require(inputs.setdefault(keys[k][a],(stage,wire))==(stage,wire),"Collision")
    print(LOCK,Counter(stage for stage,_ in inputs.values()),flush=True)
    answers=schedule(args,"write",inputs,lambda c,k:dict(answer=fill.sha(write(c,k,inputs))))
    selected={k:v[2:] for k,v in rows.items() if ranks[k]=="BCA"}
    original=schedule(args,"linked",selected,lambda c,k:dict(answer=fill.sha(linked(c,k,rows[k]))))
    if not (args.live or args.replay):
        return
    texts={}
    costs={}
    for k,v in rows.items():
        texts[k]={}
        for a,key in keys[k].items():
            ans,used=m.metered(args,lambda c:write(c,key,inputs))
            require(fill.sha(ans)==answers[key]["answer"],"Changed candidate")
            texts[k][a]=ans
            if a=="direct":
                costs[k]={"direct":used}
        if k in original:
            ans,used=m.metered(args,lambda c:linked(c,k,v))
            require(fill.sha(ans)==original[k]["answer"],"Changed original")
            costs[k]["verified"]=used
            costs[k]["has_link"]=ans is not None
            texts[k]["verified"]=ans or texts[k]["base"]
    refs={k:t.reference(q,h,role) for k,(_,role,q,h) in rows.items()}
    scores={}
    for label,model in m.JUDGES.items():
        with patch.object(fill,"ACTIVE",model):
            scores[label]=schedule(args,label,{k:[model,refs[k],texts[k]] for k in rows},
                lambda c,k:m.grade(c,NAME+"/"+label,k,refs[k],texts[k],args.assets))
    if args.replay and args.save:
        ledger={}
        for k in data:
            rec=ledger[k]=dict(order=ranks[k])
            if k in rows:
                hashes={a:fill.sha(t) for a,t in texts[k].items()}
                require(all(g[k]["answers"]==hashes for g in scores.values()),"Grade mismatches")
                rec.update(costs=costs[k],answers=hashes,scores={j:g[k]["scores"] for j,g in scores.items()})
        fill.save(args.save,dict(version=LOCK,rank=RANK,source=fill.sha(data),rows=ledger))
    print("Complete",len(data),len(rows),flush=True)


if __name__=="__main__":
    parser=options(ArgumentParser(description=__doc__))
    parser.add_argument("assets",type=Path)
    parser.add_argument("--save",type=Path)
    run(parser.parse_args())
