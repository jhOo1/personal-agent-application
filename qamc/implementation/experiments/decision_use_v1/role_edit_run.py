"""Fresh, paired editors with identical review decisions and source trials."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import router_audit as trial
from paired_jobs import local_client,options,run_jobs,validated,b,wire,FINGERPRINT
from soft_recovery import retry_writer
from confirmation_results import require
from support_results import load

NAME="role-edit-1"
ARMS={"personal":("existing","flat","bound"),"check":("generic","reported","focused")}
LOCK=b.fill.sha([trial.LOCK,FINGERPRINT,sha256(Path(__file__).read_bytes().replace(
    b"\r\n",b"\n")).hexdigest()])


def inputs(cache,key,case,path):
    view,h,draft,props,claim=case
    if path=="personal":
        run=trial.personal
        slot=run.NAME+"/"+key
        links=run.prior.read(cache,slot,view,h,draft,"participant")
        info=run.rule.scope.audit(view,links)
        witness=(run.prior.witness(cache,slot,view,h)
                 if info["closed"] and info["missing"] else None)
        req=run.conditions(view,h,draft,links,witness)[1]
        actual=trial.rule.edit(*case,corrections=links,witness=witness)
        require(actual and req["bound"]==wire(*actual,8192),"Personal review drift")
        return {a:req[a] for a in ARMS[path]}
    require(path=="check","Unknown review path")
    slot=trial.checks.NAME+"-"+claim["test"]+"/"+key
    require(trial.verified_read(cache,slot,case,True) is True,"Changed review trigger")
    prompt,body=trial.rule.edit(*case,authorized=True)
    general,neutral=trial.rule.edit(*case,authorized=True,focused=False)
    require(prompt==general and body["draft"]==neutral["draft"]==draft and
            body["assignment"]==neutral["assignment"] and set(body)==set(neutral)==
            {"assignment","draft","focus","check"},"Different edit context")
    return dict(generic=wire(prompt,neutral,8192),
                reported=wire(prompt,dict(body,private_statement=claim["quote"]),8192),
                focused=wire(prompt,body,8192))


def prepare(args):
    audit=load("router_audit")
    require(audit["lock"]==trial.LOCK and b.fill.ACTIVE=="qwen3.8-flash-next","Changed router or writer")
    roster,_,_=trial.drafts(args)
    cache=local_client(args.out)
    trials={}
    for k,path in audit["assignments"].items():
        branch,case,grade,ref=roster[k]
        require(path==branch,"Path changed")
        req=inputs(cache,k,case,path)
        require(set(req)==set(ARMS[path]) and all(json.loads(w["messages"][1]["content"])["draft"]
                                                   ==case[2] for w in req.values()),"Wrong draft")
        trials[k]=(path,req,case[2],grade,ref)
    sizes=Counter(r[0] for r in trials.values())
    require(sizes==dict(personal=27,check=133),"Trigger set changed")
    jobs={k:b.fill.sha([LOCK,k,trials[k]]) for k in sorted(trials,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),sizes,sum(len({b.fill.sha(w) for w in r[1].values()})
                                       for r in trials.values()),flush=True)
    return trials,jobs


def evaluate(c,k,trial_case):
    path,reqs,draft,rating,ref=trial_case
    slot=NAME+"/"+k
    unique={b.fill.sha(w):w for w in reqs.values()}
    samples={}
    for tag in sorted(unique,key=lambda h:b.fill.sha([slot,"write",h])):
        text=retry_writer(c,slot+"/writer","Write-exclusion",unique[tag])
        require(text.strip(),"Empty answer")
        samples[tag]=text
    answers={"draft":draft,**{a:samples[b.fill.sha(reqs[a])] for a in ARMS[path]}}
    ids={a:b.fill.sha(text) for a,text in answers.items()}
    order=list(dict.fromkeys(ids.values()))
    scores={ids["draft"]:rating}
    for digest in sorted(set(order)-scores.keys(),key=lambda h:b.fill.sha([slot,"grade",h])):
        text=next(answers[a] for a in answers if ids[a]==digest)
        scores[digest]=validated(c,slot+"/grade","PersistJudge",b.wires.judge_wire(ref,text),
            lambda s:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,s)))
    return dict(path=path,unique=len(unique),answers=ids,groups={a:order.index(v) for a,v in ids.items()},
                scores={a:scores[v] for a,v in ids.items()})


def main(args):
    trials,jobs=prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,trials[k]))
    if args.save and (args.live or args.replay):
        rows={}
        for k,digest in jobs.items():
            r=json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Wrong receipt")
            r.pop("answers")
            rows[k]=r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
