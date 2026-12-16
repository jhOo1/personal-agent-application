"""Screen new authored questions, then predict roles with the frozen Qwen reader."""
from argparse import ArgumentParser
from pathlib import Path
import json
import os

import profile_rank as p
from paired_jobs import options,run_jobs
from confirmation_results import require

HERE=Path(__file__).resolve().parent
src=p.trial.sampler.roster
fill=p.b.fill
NAME="fresh-rank-1"
DOMAINS=("home","weekend","learning")


def scenes():
    cases={}
    for domain in DOMAINS:
        qs=json.loads((HERE/("fresh_"+domain+".json")).read_bytes())
        require(len(qs)==12, "Wrong domain size")
        for i,r in enumerate(qs):
            require(set(r)=={"question",*src.TYPES}, "Unknown field")
            for role in src.TYPES:
                require(len(r[role])==2,"Expected two histories per role")
                for hist in r[role]:
                    topic=f"{domain}-{i:02d}"
                    k=fill.sha([NAME,r["question"],hist])[:16]
                    require(k not in cases and isinstance(hist,str),"Duplicate assignment")
                    cases[k]=[topic,role,r["question"],hist]
    return dict(sorted(cases.items()))


def screen(cases,archive):
    pool,formal=src.load(archive)
    require(src.digest([pool,formal])==src.SOURCE_DIGEST,"Unexpected public sample")
    questions=src.NearIndex({src.norm(r["question"]) for r in pool+formal})
    records=src.NearIndex({src.norm(s) for r in pool for s in src.records(r)} |
                          {src.norm(s) for r in formal for s in src.public(r)})
    seen=set()
    duplicates=[]
    for k,(topic,_,q,h) in cases.items():
        if topic not in seen:
            if questions.matches(src.norm(q)):
                duplicates.append((topic,"question"))
            seen.add(topic)
            questions.add(src.norm(q))
        if records.matches(src.norm(h)):
            duplicates.append((topic,k))
        records.add(src.norm(h))
        task,mem=p.trial.assignment(q,h)
        require(task==dict(query=q,current_context="",facts=[]) and
                mem==[dict(memory_id="M0",text=h)],"Altered request")
    require(len(seen)==36 and len(cases)==216,"Panel coverage")
    print("overlap screen",duplicates,flush=True)
    require(not duplicates,"Review overlaps before any prediction")


class RankOnly:
    def __init__(self,client):
        self.client=client

    def ask(self,slot,stage,req):
        require(stage=="IPE" and slot.startswith(p.NAME+"/"),"Unexpected stage")
        return self.client.ask(NAME+slot[len(p.NAME):],stage,req)


def rank(client,k,row):
    return p.rank(RankOnly(client),k,row)


def reached(k,row):
    class Start(Exception):
        pass
    class Inspect:
        def ask(self,slot,stage,req):
            raise Start(stage)
    try:
        p.trial.previous.prior.advice.control(Inspect(),k,*p.trial.assignment(*row[2:]))
    except Start as e:
        require(str(e) in ("IPE","Writer","ExtensionRoute"),"Unexpected dispatcher")
        return str(e)=="IPE"
    raise ValueError("No action")


def jobs(cases):
    lock=fill.sha([p.LOCK,p.file_hash(__file__),p.file_hash(HERE/"FRESH.md"),cases])
    out={k:fill.sha([lock,k,row[2:]]) for k,row in cases.items() if reached(k,row)}
    require(len(out)==187,"Unexpected dispatch count")
    return out


def main(args):
    os.environ["TIKTOKEN_CACHE_DIR"]=str(args.root/"token-cache")
    require(fill.ACTIVE=="qwen3.8-flash-next","Wrong model")
    cases=scenes()
    screen(cases,args.assets/"rp.zip")
    tasks=jobs(cases)
    print(NAME,fill.sha(tasks),len(tasks),flush=True)
    run_jobs(args,NAME,tasks,lambda c,k:rank(c,k,cases[k]))


if __name__=="__main__":
    parser=options(ArgumentParser(description=__doc__))
    parser.add_argument("assets",type=Path)
    main(parser.parse_args())
