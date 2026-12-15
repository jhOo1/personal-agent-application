"""Factor a draft correction into permitted record uses on three fixed panels."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

import anchored_run as prior
import anchored_results as stats
from confirmation_results import require
from paired_jobs import b, ask, wire, local_client, options, FINGERPRINT, run_jobs, validated
from qamc import revision_rights as policy
from support_results import load

rev = prior.rev
NAME = "revision-rights-1"
ARMS = ("bundle","local","separate")
LOCK = b.fill.sha([prior.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                  for f in (policy.__file__,__file__)]])


def proposal(client,key,view,records):
    reader = rev.previous.prior.rule
    prompt,data = reader.inquiry(view,records,"linked")
    raw = ask(client,rev.NAME+"/"+key+"/independent","Review",wire(prompt,data,4096))
    try:
        return reader.parse(data,raw)
    except (ValueError,KeyError,TypeError):
        return None


def drafts(args,cache,wave,k,case,original,row):
    prompt,v,h,_,ref = case
    client = prior.FixedDraft(cache,k,original[k][0],wire(prompt,v,8192)) if wave=="fixed" else cache
    info,draft,links = rev.check(client,k,case,replay=wave=="discovery")
    require(all(x==row[f] for f,x in info.items()) and info["edit"],"Different review")
    witness = None
    if info["closed"]:
        witness = (rev.previous.prior.review(cache,k,v,h,"linked") if wave=="discovery"
                   else proposal(client,k,v,h))
    require(policy.permission.agreement(links,witness)==row["overlap"],"Different witness")
    folder,slot = rev.NAME,rev.NAME+"/"+k+"/revision"
    if wave=="fixed":
        folder,slot = prior.NAME,prior.NAME+"/"+k+"/edit"
    if wave=="discovery":
        folder = rev.first.NAME if load("draft_link")["rows"][k]["valid"] else rev.previous.normalized.NAME
        slot = rev.first.NAME+"/"+k+"/revision"
    raw = json.loads((args.out/folder/(k+".json")).read_bytes())
    require(raw["answers"]["draft"]==b.fill.sha(draft) and
            raw["scores"]["draft"]==row["scores"]["draft"] and
            raw["scores"]["linked"]==row["scores"]["linked"],"Different source draft")
    specs = {}
    for a in ARMS:
        form = policy.project(v,h,draft,links,witness,a)
        specs[a] = wire(*form,8192) if form else None
    bundle = rev.first.retry_writer(cache,slot,"Write-exclusion",specs["bundle"])
    require(b.fill.sha(bundle)==raw["answers"]["linked"],"Archived edit mismatch")
    return (draft,bundle,row["scores"]["draft"],row["scores"]["linked"],specs,ref)


def prepare(args):
    cases,original,_ = prior.prepare(args)
    cache = local_client(args.out)
    studies = dict(discovery=stats.original.discovery(),fresh=load("revision")["rows"],
                   fixed=load("anchored")["rows"])
    inputs,patterns = {},Counter()
    for wave,rows in studies.items():
        for k,row in rows.items():
            if not row["edit"]:
                continue
            label = wave+"_"+k
            trial = inputs[label] = drafts(args,cache,wave,k,cases[k],original,row)
            specs = trial[4]
            patterns[(wave,)+tuple(specs[a]!=specs["bundle"] for a in ARMS[1:])] += 1
    jobs = {k:b.fill.sha([LOCK,k,inputs[k]]) for k in sorted(inputs,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),b.fill.sha(jobs),flush=True)
    print(patterns,len(inputs),flush=True)
    return inputs,jobs


def evaluate(client,label,case):
    draft,bundle,baseline,earlier,specs,ref = case
    slot = NAME+"/"+label
    # A policy that sees precisely the old packet keeps the old writer draw.
    groups = [b.fill.sha(specs["bundle"])]
    ids,answers = {},{groups[0]:bundle}
    for arm in sorted(ARMS,key=lambda a:b.fill.sha([slot,a])):
        req = specs[arm]
        if req is None:
            ids[arm] = -1
            continue
        h = b.fill.sha(req)
        if h not in answers:
            answers[h] = rev.first.retry_writer(client,slot+"/edit","Write-exclusion",req)
            groups.append(h)
        ids[arm] = groups.index(h)
    grades = {b.fill.sha(draft):baseline,b.fill.sha(bundle):earlier}
    require(bundle!=draft or baseline==earlier,"Conflicting scores")
    for answer in answers.values():
        h = b.fill.sha(answer)
        if h not in grades:
            grades[h] = validated(client,slot+"/grade","PersistJudge",b.wires.judge_wire(ref,answer),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    hashes = {a:b.fill.sha(answers[groups[i]] if i>=0 else draft) for a,i in ids.items()}
    return dict(groups=ids,answers=hashes,scores={a:grades[h] for a,h in hashes.items()})


def main(args):
    inputs,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,inputs[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale record")
            r.pop("answers")
            rows[k] = r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
