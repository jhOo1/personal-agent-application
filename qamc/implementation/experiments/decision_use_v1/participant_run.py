"""Compare two fresh review prompts and two execution orders on verified candidate drafts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import rights_run as source
from paired_jobs import b,wire,ask,validated,run_jobs,options,FINGERPRINT
from confirmation_results import require
from qamc import participant_review as rule, draft_bundle

NAME = "participant-review-1"
READERS = ("ordinary","participant")
ARMS = ("draft","ordinary","ordinary_first","participant","participant_first")
LOCK = b.fill.sha([source.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (rule.__file__,draft_bundle.__file__,__file__)]])


def prepare(args):
    cases,original,base = source.prior.prepare(args)
    jobs = {k:b.fill.sha([LOCK,k,base[k]]) for k in sorted(base,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),b.fill.sha(jobs),flush=True)
    return cases,original,jobs


def read(client,slot,view,records,draft,reader):
    prompt,data = rule.inquiry(view,records,draft,reader)
    raw = ask(client,slot+"/"+reader,"Review",wire(prompt,data,4096))
    try:
        return draft_bundle.parse(data,raw)
    except (ValueError,TypeError,KeyError):
        return None


def witness(client,slot,view,records):
    independent = source.rev.previous.prior.rule
    prompt,data = independent.inquiry(view,records,"linked")
    raw = ask(client,slot+"/witness","Review",wire(prompt,data,4096))
    try:
        return independent.parse(data,raw)
    except (ValueError,TypeError,KeyError):
        return None


def deliveries(client,key,case,draft):
    _,view,records,_,_ = case
    slot = NAME+"/"+key
    proposals = {a:read(client,slot,view,records,draft,a)
                 for a in sorted(READERS,key=lambda a:b.fill.sha([slot,a]))}
    needed = any(r["closed"] and r["missing"] for r in
                 (rule.rights.scope.audit(view,p) for p in proposals.values()))
    corroboration = witness(client,slot,view,records) if needed else None
    decisions,requests = {},{}
    for arm,links in proposals.items():
        info = decisions[arm] = rule.decision(view,links,corroboration)
        if info["edit"]:
            for first in (False,True):
                form = rule.project(view,records,draft,links,corroboration,first)
                require(form is not None,"Lost authorized edit")
                requests[arm+("_first" if first else "")] = wire(*form,8192)
    texts,groups = dict.fromkeys(ARMS,draft),dict.fromkeys(ARMS,0)
    seen = {}
    for a in sorted(requests,key=lambda a:b.fill.sha([slot,"write",a])):
        req = requests[a]
        h = b.fill.sha(req)
        if h not in seen:
            response = source.rev.first.retry_writer(client,slot+"/edit","Write-exclusion",req)
            seen[h] = (len(seen)+1,response)
        groups[a],texts[a] = seen[h]
    return decisions,groups,texts


def evaluate(client,key,case,original):
    draft,rating = original
    info,groups,texts = deliveries(client,key,case,draft)
    hashes = {a:b.fill.sha(text) for a,text in texts.items()}
    grades = {hashes["draft"]:rating}
    ref = case[4]
    for a in sorted(ARMS,key=lambda a:b.fill.sha([NAME,key,"grade",a])):
        if hashes[a] not in grades:
            req = b.wires.judge_wire(ref,texts[a])
            grades[hashes[a]] = validated(client,NAME+"/"+key+"/grade","PersistJudge",req,
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    ids = list(dict.fromkeys(hashes.values()))
    return dict(decisions=info,groups=groups,answers=hashes,
                identical={a:ids.index(h) for a,h in hashes.items()},
                scores={a:grades[h] for a,h in hashes.items()})


def main(args):
    cases,original,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],original[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale review")
            r.pop("answers")
            rows[k] = r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
