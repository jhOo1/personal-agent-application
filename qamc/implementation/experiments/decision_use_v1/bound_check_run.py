"""Independent review and matched edits on all eligible original responses."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import participant_run as prior
from confirmation_results import require
from paired_jobs import b,wire,validated,options,run_jobs,FINGERPRINT
from qamc import revision_boundary as rule

NAME = "bound-review-1"
ARMS = ("draft","full","skip","bound","flat","existing")
LOCK = b.fill.sha([prior.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                              for f in (rule.__file__,__file__)]])


def prepare(args):
    cases,original,parent = prior.prepare(args)
    jobs = {k:b.fill.sha([LOCK,k,parent[k]]) for k in sorted(parent,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),b.fill.sha(jobs),flush=True)
    return cases,original,jobs


def conditions(view,history,draft,links,witness):
    info = prior.rule.decision(view,links,witness)
    extra = rule.extra_sources(view,links)
    info["extra"] = len(extra)
    specs = {}
    if info["edit"]:
        project = rule.scope.draft_link.project
        specs["full"] = wire(*project(view,history,draft,links,"linked"),8192)
        if not info["unmet"]:
            specs["skip"] = specs["full"]
        permitted = rule.project(view,history,draft,links,witness)
        if permitted is not None:
            specs["bound"] = wire(*permitted,8192)
            require(specs["bound"]==specs["full"],"Unmatched edit")
            prompt,packet = project(view,history,draft,links,"flat")
            kept = {k:v for k,v in packet["records"].items() if k not in extra}
            specs["flat"] = wire(prompt,packet,8192)
            specs["existing"] = wire(prompt,dict(packet,records=kept),8192)
            require((specs["flat"]!=specs["existing"])==bool(extra),"Record ablation changed")
    return info,specs


def deliveries(client,k,case,draft):
    _,view,records,_,_ = case
    slot = NAME+"/"+k
    links = prior.read(client,slot,view,records,draft,"participant")
    audit = rule.scope.audit(view,links)
    witness = (prior.witness(client,slot,view,records)
               if audit["closed"] and audit["missing"] else None)
    info,specs = conditions(view,records,draft,links,witness)
    answers = dict.fromkeys(ARMS,draft)
    unique = {}
    for a in sorted(("full","existing","flat"),key=lambda a:b.fill.sha([slot,a])):
        if a not in specs:
            continue
        req = specs[a]
        key = b.fill.sha(req)
        if key not in unique:
            unique[key] = prior.source.rev.first.retry_writer(client,slot+"/edit","Write-exclusion",req)
    for a,req in specs.items():
        answers[a] = unique[b.fill.sha(req)]
    return info,answers


def evaluate(client,k,case,original):
    draft,rating = original
    info,answers = deliveries(client,k,case,draft)
    ids = {a:b.fill.sha(t) for a,t in answers.items()}
    groups = list(dict.fromkeys(ids.values()))
    grades = {ids["draft"]:rating}
    ref = case[4]
    for a in sorted(ARMS,key=lambda a:b.fill.sha([NAME,k,"grade",a])):
        if ids[a] not in grades:
            grades[ids[a]] = validated(client,NAME+"/"+k+"/score","PersistJudge",
                b.wires.judge_wire(ref,answers[a]),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    return dict(info=info,answers=ids,groups={a:groups.index(v) for a,v in ids.items()},
                scores={a:grades[v] for a,v in ids.items()})


def main(args):
    cases,original,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],original[k]))
    if args.save and (args.live or args.replay):
        rows={}
        for k,digest in jobs.items():
            r=json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Mismatched cache")
            r.pop("answers")
            rows[k]=r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
