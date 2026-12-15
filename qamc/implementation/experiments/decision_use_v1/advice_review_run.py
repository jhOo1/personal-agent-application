"""Reconsider a missing use on a concrete draft, independent of the reference role."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import os
import json

import role_instruction_run as direct
import unified_grading_results as joined
from qamc import draft_link as link, participant_review as participant
from confirmation_results import require
from paired_jobs import FINGERPRINT, b, local_client, ask, wire, options, run_jobs
from support_results import load

trial = direct.trial
NAME = "advice-review-1"
LOCK = b.fill.sha([direct.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                for f in (link.__file__,participant.__file__,__file__)]])


def check_body(task, records, draft):
    require(len(records)==1 and draft.strip(),"Expected a single-record draft")
    return dict(assignment=task, draft=draft, records=link.catalog(records))


def select(body, raw):
    try:
        links = link.parse(body,raw)
    except (ValueError, TypeError, KeyError):
        return "invalid",None
    if not links:
        return "keep",None
    require({s for _,_,ids in links for s in ids}==set(body["records"]),"Missing source")
    # As in personal revision, the editor receives the source, without the reviewer's text.
    return "edit",wire(link.EDIT,body,8192)


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    c = local_client(args.out)
    ex = trial.previous
    votes = load("priority")
    rows,changed,_ = joined.recover()
    data = {}
    cases = ex.cases(args.assets)
    for r in rows:
        k = r["label"]
        if k not in votes or k in changed or not trial.policy.should_read(
                votes[k]["action"],votes[k]["order"],r["positions"]):
            continue
        require(r["wave"]=="exception","Unexpected advice origin")
        _,_,task,records,ref = cases[k]
        client = ex.Fresh(c)
        draft,meta = ex.prior.advice.control(client,k,task,records)
        old = json.loads((args.out/ex.NAME/(k+".json")).read_bytes())
        require(old["input"]==b.fill.sha([ex.LOCK,k,cases[k]]) and old["policy"]==FINGERPRINT
                and old["answers"]["v41"]==b.fill.sha(draft) and meta["action"]==votes[k]["action"]
                and old["scores"]["v41"]==r["scores"]["v41"],"Released input drift")
        packet = ex.prior.support.compile_policy(client,k,task,records)[1]
        require(not trial.policy.source_exception.sources(packet),"Record already in use")
        prompt,view = ex.prior.support.action.writer(packet,"use")
        data[k] = (check_body(task,records,draft),ref,r["scores"]["v41"],
                   direct.alternatives(prompt,view,records))
    require(len(data)==8,"Different released roster")
    sample,_ = trial.sampler.sample(args.assets/"rp.zip")
    require(trial.sampler.rank(sample)==trial.DIGEST,"Auxiliary roster drift")
    for r in direct.verified(load("intent"),load("intent_meta")):
        if r["groups"]["strict"] or not trial.policy.should_read(r["action"],r["order"],1):
            continue
        k = r["label"]
        _,role,q,p = sample[k]
        task,records = trial.assignment(q,p)
        client = trial.Trial(c,k)
        drafts,groups,order,action = trial.generate(client,k,task,records)
        draft = drafts[groups["v41"]]
        old = json.loads((args.out/trial.NAME/(k+".json")).read_bytes())
        require(order==r["order"] and action==r["action"] and old["scores"]["v41"]==r["scores"]["v41"]
                and old["answers"]["v41"]==b.fill.sha(draft) and groups["first"]=="base","Auxiliary drift")
        data[k] = (check_body(task,records,draft),trial.reference(q,p,role),r["scores"]["v41"],{})
    require(len(data)==13,"Different auxiliary roster")
    jobs = {k:b.fill.sha([LOCK,k,data[k]]) for k in sorted(data,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),len(jobs),flush=True)
    return data,jobs


def evaluate(client,k,case,assets):
    body,ref,prior,controls = case
    slot = NAME+"/"+k
    raw = ask(client,slot+"/inspect","Review",wire(link.REVIEW+participant.SCOPE,body,4096))
    decision,request = select(body,raw)
    requests = dict(controls)
    if request:
        requests["review"] = request
    drafts = dict(review=body["draft"])
    for a in sorted(requests,key=lambda a:b.fill.sha([slot,a])):
        drafts[a] = trial.retry_writer(client,slot+"/"+a,"Write-exclusion",requests[a])
        require(drafts[a].strip(),"Empty answer")
    known = {b.fill.sha(body["draft"]):prior}
    grades = {}
    for a in sorted(drafts,key=lambda a:b.fill.sha([slot,"grade",a])):
        token = b.fill.sha(drafts[a])
        if token not in known:
            known[token] = trial.previous.prior.advice.grade(ref,drafts[a],assets,trial.Trial(client,slot+"/"+a))
            require(None not in known[token].values(),"Missing grade")
        grades[a] = known[token]
    return dict(decision=decision,changed=drafts["review"]!=body["draft"],scores=grades,
                answers={a:b.fill.sha(t) for a,t in drafts.items()})


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    data,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,data[k],args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,h in jobs.items():
            obs = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(obs.pop("policy")==FINGERPRINT and obs.pop("input")==h,"Wrong receipt")
            obs.pop("answers")
            rows[k]=obs
        b.fill.save(args.save,dict(version=LOCK,inputs=b.fill.sha(jobs),rows=rows))
