"""Let a source nominate a draft check and keep its private content out of the editor."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import os

import independent_run as trial
import revision_archive as archive
from paired_jobs import FINGERPRINT, ask, b, local_client, options, run_jobs, validated, wire
from confirmation_results import require
from support_results import load
from qamc import draft_judgment as rule

NAME = "draft-judgment-1"
ARMS = ("public","private")
LOCK = b.fill.sha([trial.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                  for f in (rule.__file__,__file__,archive.__file__)]])
SIZE = {"interpretation":125,"measurement":168}


def roster(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    jobs,public,entries = trial.prepare(args)
    linked = {}
    for token,digest in jobs.items():
        r = json.loads((args.out/trial.READ/(token+".json")).read_bytes())
        require(r["input"]==digest and r["policy"]==FINGERPRINT,"Stale link")
        if r["link"]:
            linked[token] = rule.basis.grounded(*public[token],r["link"])
    cache = local_client(args.out)
    sources = archive.origins()
    scores = archive.stats.panels(archive.stats.discovery())[3]["archive"]
    inputs = {}
    prior = load("independent")["rows"]
    for key,(token,system,view,ref) in sorted(entries.items()):
        if token not in linked:
            continue
        link = linked[token]
        require(prior[key]["test"]==link["test"],"Inconsistent earlier read")
        if link["test"]!=args.topic:
            continue
        task,h = public[token]
        draft,rating = archive.retrieve(cache,args.out,key,(system,view,h,None,ref),sources[key])
        i,j = map(int,key.split("-"))
        require(scores[i][j]==rating and rule.packet(view,h,draft,link) is not None,"Archive drift")
        inputs[key] = view,h,link,draft,rating,ref
    require(len(inputs)==SIZE[args.topic],"Missing targets")
    name = NAME+"-"+args.topic
    jobs = {k:b.fill.sha([LOCK,k,inputs[k]]) for k in sorted(inputs,key=lambda k:b.fill.sha([name,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),b.fill.sha(jobs),len(jobs),flush=True)
    return name,inputs,jobs


def evaluate(c,slot,case):
    view,h,link,draft,grade,ref = case
    flags = {}
    for arm in sorted(ARMS,key=lambda a:b.fill.sha([slot,a])):
        prompt,data = rule.review(view,h,draft,link,arm=="private")
        raw = ask(c,slot+"/read","Review",wire(prompt,data,4096))
        try:
            flags[arm] = rule.locate(draft,raw)
        except (TypeError,ValueError):
            flags[arm] = None

    # Only the binary authorization varies between arms. Reuse the same edit on overlap.
    edit = rule.project(view,h,draft,link,any(flags.values()))
    answer,score = draft,grade
    if edit:
        answer = trial.retry_writer(c,slot+"/edit","Write-exclusion",wire(*edit,8192))
        if answer!=draft:
            score = validated(c,slot+"/score","PersistJudge",b.wires.judge_wire(ref,answer),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    require(type(score) is int,"Missing judgment")
    return dict(flags=flags,changed=answer!=draft,before=grade,after=score,answer=b.fill.sha(answer))


def main(args):
    name,inputs,jobs = roster(args)
    run_jobs(args,name,jobs,lambda c,k:evaluate(c,name+"/"+k,inputs[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out/name/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Different case")
            r.pop("answer")
            rows[k] = r
        b.fill.save(args.save,dict(version=LOCK,topic=args.topic,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    p.add_argument("--topic",choices=rule.TOPICS,required=True)
    main(p.parse_args())
