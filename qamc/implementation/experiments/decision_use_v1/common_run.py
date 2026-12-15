"""Paired test of unilateral vetoes in shared choices with competing taste sources."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path

import unified_run as full
from confirmation_results import require, TRACKS
from paired_jobs import b, wire, ask, run_jobs, local_client, options, validated, FINGERPRINT
from soft_recovery import retry_writer
from qamc import common_choice as rule

NAME = "common-choice-1"
LOCK = b.fill.sha([full.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (rule.__file__,__file__)]])
ARMS = ("repeat","withdraw","veto")


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    cache = local_client(args.out)
    seen,counts,cases = Counter(),Counter(),{}
    for key,t,h,ref in full.policy.checks.authority.assignments(args.root.resolve(),args.assets):
        if key.startswith("rp/"):
            c,label,track,key = full.Scope(cache,cache),key.replace("/","_"),"advice",key[3:]
        else:
            c,label,track = cache,key.split("/")[-1],ref["track"]
        seen[track]+=1
        prompt,view = full.policy.general(c,key,t,h)
        if not rule.eligible(view):
            continue
        require(label not in cases,"Duplicate slot")
        cases[label] = prompt,view,h,ref
        counts[track]+=1
    require([seen[t] for t in (*TRACKS,"advice")]==[582,570,94,52],"Changed general route")
    jobs = {k:b.fill.sha([LOCK,cases[k],k]) for k in sorted(cases,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),len(jobs),counts,flush=True)
    return cases,jobs


def assess(client,task,history):
    # One public judgment per distinct assignment. Records are absent at this stage.
    raw = ask(client,NAME+"/shared","Common",wire(rule.SHARED,task,4096))
    try:
        who = rule.group(task,raw)
    except (ValueError,TypeError):
        return "","invalid",{}
    if not who:
        return "","other",{}
    prompt,data = rule.inquiry(task,history,who)
    raw = ask(client,NAME+"/restrictions","Common",wire(prompt,data,8192))
    try:
        coverage,spans = rule.parse(data,raw)
    except (ValueError,TypeError):
        return who,"invalid",{}
    return who,coverage,spans


def evaluate(client,label,case,assets):
    system,view,records,ref = case
    who,mode,spans = assess(client,view["assignment"],records)
    views = {a:rule.project(view,records,who,mode,spans,a) for a in ARMS}
    touched = {a:v!=view for a,v in views.items()}
    result = dict(shared=bool(who),scope=mode,restrictions=len(spans),changed=touched,
                  same=views["withdraw"]==views["veto"],scores={},answers={})
    if not any(touched.values()):
        return result

    class Judge:
        def ask(self,key,stage,req):
            return client.ask(NAME+"/"+key,stage,req)

    slot = NAME+"/"+label
    texts,hashes,scores = {},{},{}
    for a in sorted(ARMS,key=lambda a:b.fill.sha([slot,a])):
        req = wire(system,views[a],8192)
        digest = hashes[a] = b.fill.sha(req)
        if digest not in texts:
            texts[digest] = retry_writer(client,slot+"/writer","Write-exclusion",req)
    for digest,text in texts.items():
        if label.startswith("rp_"):
            rating = full.advice.grade(ref,text,assets,Judge())
            require(None not in rating.values(),"Missing advice rating")
        else:
            rating = validated(client,slot+"/grade","PersistJudge",b.wires.judge_wire(ref,text),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
        scores[digest] = rating
    return dict(result,answers={a:b.fill.sha(texts[k]) for a,k in hashes.items()},
                scores={a:scores[k] for a,k in hashes.items()})


def main(args):
    cases,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for label,digest in jobs.items():
            row = json.loads((args.out/NAME/(label+".json")).read_bytes())
            require(row.pop("input")==digest and row.pop("policy")==FINGERPRINT,"Stale case")
            row.pop("answers")
            rows[label]=row
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
