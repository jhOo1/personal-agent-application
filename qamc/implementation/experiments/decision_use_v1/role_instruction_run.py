"""Condition the same writer on an explicit role using a frozen reader, plan and record."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import os

import intent_run as trial
from confirmation_results import require
from intent_results import prepare as verified, LOCK as PARENT
from paired_jobs import b, local_client, options, run_jobs, wire, FINGERPRINT
from support_results import load

NAME = "advice-instruction-1"
LOCK = b.fill.sha([trial.LOCK,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])
ACTIONS = {
    "optional": "Use the supplied preference as optional support for the answer. "
                "It may refine the choice while leaving other suitable options open.",
    "decisive": "Use the supplied preference as the main criterion for the answer. "
                "Let it determine the choice among options that satisfy the request.",
}


def alternatives(prompt, view, records):
    outline = trial.policy.source_exception.retain(view,set())
    body = dict(outline,records=records)
    require(len(records)==1 and not trial.policy.source_exception.sources(outline), "Expected one raw record")
    return {a:wire(prompt,dict(body, instruction=instruction),8192)
            for a,instruction in ACTIONS.items()}


def prepare(args):
    require(PARENT==trial.LOCK, "Changed reader")
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    cache = local_client(args.out)
    cases,_ = trial.sampler.sample(args.assets/"rp.zip")
    require(trial.sampler.rank(cases)==trial.DIGEST, "Changed roster")
    rows = verified(load("intent"),load("intent_meta"))
    data = {}
    for r in rows:
        if not (r["groups"]["first"] or trial.policy.should_read(r["action"],r["order"],1)):
            continue
        key = r["label"]
        q,role,text,record = cases[key]
        require((r["question"],r["role"])==(q,role),"Mismatched reference")
        client = trial.Trial(cache,key)
        task,mem = trial.assignment(text,record)
        drafts,groups,order,action = trial.generate(client,key,task,mem)
        saved = json.loads((args.out/trial.NAME/(key+".json")).read_bytes())
        require(saved["policy"]==FINGERPRINT and saved["input"]==b.fill.sha([trial.LOCK,key,cases[key]])
                and (action,order)==(r["action"],r["order"]), "Parent changed")
        packet = trial.previous.prior.support.compile_policy(client,key,task,mem)[1]
        prompt,view = trial.previous.prior.support.action.writer(packet,"use")
        outline = trial.policy.source_exception.retain(view,set())
        if r["groups"]["first"]:
            require(groups["flat"]==b.fill.sha(wire(prompt,dict(outline,records=mem),8192)),
                    "Different raw-record input")
        else:
            require(order=="BCA" and not trial.policy.source_exception.sources(view),
                    "Unexpected extra case")
        known = {}
        for arm in trial.ARMS:
            token = b.fill.sha(drafts[groups[arm]])
            require(token==saved["answers"][arm] and r["scores"][arm]==saved["scores"][arm],
                    "Response or grade drift")
            require(known.setdefault(token,r["scores"][arm])==r["scores"][arm],
                    "Inconsistent grading of identical text")
        data[key] = (alternatives(prompt,view,mem),trial.reference(text,record,role),known)
    require(len(data)==57, "Wrong trigger set")
    jobs = {k:b.fill.sha([LOCK,k,data[k]]) for k in sorted(data,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),len(jobs),flush=True)
    return data,jobs


def evaluate(client,key,case,assets):
    requests,ref,known = case
    slot = NAME+"/"+key
    drafts = {}
    for a in sorted(ACTIONS,key=lambda a:b.fill.sha([slot,a])):
        drafts[a] = trial.retry_writer(client,slot+"/write/"+a,"Write-exclusion",requests[a])
        require(drafts[a].strip(),"Empty output")
    scores = dict(known)
    for a in sorted(ACTIONS,key=lambda a:b.fill.sha([slot,"grade",a])):
        token = b.fill.sha(drafts[a])
        if token not in scores:
            grade = trial.previous.prior.advice.grade(ref,drafts[a],assets,trial.Trial(client,slot+"/"+a))
            require(None not in grade.values(),"Incomplete score")
            scores[token] = grade
    ids = {a:b.fill.sha(drafts[a]) for a in ACTIONS}
    return dict(answers=ids,scores={a:scores[v] for a,v in ids.items()},
                fresh=len(scores)-len(known))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    data,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,data[k],args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for key,digest in jobs.items():
            obs = json.loads((args.out/NAME/(key+".json")).read_bytes())
            require(obs.pop("policy")==FINGERPRINT and obs.pop("input")==digest,"Mismatched receipt")
            obs.pop("answers")
            rows[key] = obs
        b.fill.save(args.save,dict(version=LOCK,inputs=b.fill.sha(jobs),rows=rows))
