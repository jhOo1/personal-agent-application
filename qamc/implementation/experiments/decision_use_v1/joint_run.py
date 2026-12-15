"""Test beneficiary standing and individual refusal on the prior shared-choice roster."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import consent_run as prior
from confirmation_results import require
from paired_jobs import b,wire,ask,local_client,run_jobs,validated,FINGERPRINT,options
from qamc import joint_use as rule
from support_results import load

NAME = "joint-use-1"
ARMS = ("repeat","withdraw","restrict","untyped")
LOCK = b.fill.sha([prior.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (rule.__file__,__file__)]])


def prepare(args):
    roster,base = prior.prepare(args)
    earlier = load("consent")["rows"]
    cache = local_client(args.out)
    require(earlier.keys()==roster.keys(),"Stale assignment")
    inputs = {}
    for k,case in roster.items():
        new = k.startswith("additional_")
        if new:
            task,h,ref=case
            key = b.fill.sha([task,h])[:16]
            system,v = prior.parent.full.policy.general(prior.Scope(cache,k),key,task,h)
        else:
            system,v,h,ref=case
        task = v["assignment"]
        who = ""
        if rule.shared_consent.base.eligible(v):
            folder = prior.NAME if new else prior.parent.NAME
            raw = ask(cache,folder+"/shared","Common",wire(rule.shared_consent.base.SHARED,task,4096))
            try:
                who = rule.shared_consent.base.group(task,raw)
                state = "shared" if who else "other"
            except (TypeError,ValueError):
                state = "invalid"
        else:
            state = "ineligible"
        require(state==earlier[k]["screen"],"Stale public check")
        inputs[k] = system,v,h,ref,who
    jobs = {k:b.fill.sha([LOCK,k,inputs[k],base[k]]) for k in
            sorted(inputs,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),b.fill.sha(jobs),flush=True)
    print(len(jobs),sum(bool(r[-1]) for r in inputs.values()),flush=True)
    return inputs,jobs


def evaluate(client,k,case,assets,earlier):
    system,v,h,ref,who = case
    additional = k.startswith("additional_")
    answer = None
    if who:
        prompt,data = rule.inquiry(v,h,who)
        raw = ask(client,NAME+"/"+k+"/read","Common",wire(prompt,data,8192))
        try:
            answer = rule.parse(data,raw)
        except (ValueError,TypeError):
            pass
    views = dict(repeat=v)
    for a in ARMS[1:]:
        views[a] = rule.project(v,h,who,answer,a)
    role,covered,limits = answer or ("invalid" if who else "idle",set(),set())
    groups,requests = {},{}
    for a in ARMS:
        req = wire(system,views[a],8192)
        nonce = b.fill.sha(req)
        groups[a] = requests.setdefault(nonce,(len(requests),req))[0]
    row = dict(role=role,other=len(covered),limits=len(limits),groups=groups)
    if len(requests)==1:
        scores = dict.fromkeys(ARMS,earlier["scores"]["repeat"]) if additional else {}
        return dict(row,scores=scores,answers={})
    # Preserve the same writer and grader slot as the prior study. The journal also
    # keys on the entire model request, so byte-identical inputs reuse the old draw.
    scope = prior.Scope(client,k)
    grades,answers = {},{}
    for idx,req in sorted(requests.values(),key=lambda x:b.fill.sha([NAME,k,x[0]])):
        text = prior.parent.retry_writer(scope,"write","Write-exclusion",req)
        digest = answers[idx] = b.fill.sha(text)
        if digest in grades:
            continue
        if additional or k.startswith("rp_"):
            g = prior.parent.full.advice.grade(ref,text,assets,scope)
            require(None not in g.values(),"Incomplete grade")
        else:
            g = validated(scope,"score","PersistJudge",b.wires.judge_wire(ref,text),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
        grades[digest] = g
    hashes = {a:answers[i] for a,i in groups.items()}
    scores = {a:grades[d] for a,d in hashes.items()}
    if earlier["scores"]:
        require(scores["repeat"]==earlier["scores"]["repeat"],"Original draw changed")
    return dict(row,scores=scores,answers=hashes)


def main(args):
    inputs,jobs = prepare(args)
    prior_rows = load("consent")["rows"]
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,inputs[k],args.assets,prior_rows[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale record")
            r.pop("answers")
            rows[k]=r
        print(Counter(r["role"] for r in rows.values()))
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
