"""Compare a fresh draft, a flat supplement and corrections linked to that same draft."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import owner_run as prior
from confirmation_results import require
from paired_jobs import b, ask, options, run_jobs, FINGERPRINT, wire, validated
from soft_recovery import retry_writer
from qamc import draft_link as rule

NAME = "draft-link-1"
LOCK = b.fill.sha([prior.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (rule.__file__,__file__)]])
ARMS = ("draft","flat","linked")


def prepare(args):
    cases, keys = prior.prepare(args)
    jobs = {k:b.fill.sha([LOCK,keys[k]]) for k in sorted(keys,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),len(jobs),flush=True)
    return cases, jobs


def read(client, slot, view, records, draft):
    system, data = rule.inquiry(view, records, draft)
    text = ask(client, slot+"/review","Review",wire(system,data,4096))
    try:
        return rule.parse(data,text)
    except (ValueError, TypeError, KeyError):
        return None


def evaluate(client,key,case):
    prompt,view,records,_,ref = case
    slot = NAME+"/"+key
    draft = retry_writer(client,slot+"/draft","Write-exclusion",wire(prompt,view,8192))
    links = read(client,slot,view,records,draft)
    selected = {s for _,_,ids in links or [] for s in ids}
    shown = rule.personal_links.visible(view)
    texts = {"draft":draft}
    for a in sorted(ARMS[1:],key=lambda a:b.fill.sha([slot,a])):
        request = rule.project(view, records,draft,links,a)
        texts[a] = draft if not request else retry_writer(
            client,slot+"/revision","Write-exclusion",wire(*request,8192))
    hashes = {a:b.fill.sha(t) for a,t in texts.items()}
    ratings = {}
    for arm in sorted(ARMS,key=lambda a:b.fill.sha([slot,"grade",a])):
        if hashes[arm] in ratings:
            continue
        req = b.wires.judge_wire(ref,texts[arm])
        ratings[hashes[arm]] = validated(client,slot+"/grade","PersistJudge",req,
            lambda text:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,text)))
    require(None not in ratings.values(),"Missing grade")
    return dict(valid=links is not None,operations=[op for _,op,_ in links or []],
                selected=len(selected),new=len(selected-shown),closed=not shown,
                same={a:hashes[a]==hashes["draft"] for a in ARMS[1:]},
                answers=hashes,scores={a:ratings[h] for a,h in hashes.items()})


def main(args):
    cases,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k]))
    if not args.save or not (args.live or args.replay):
        return
    rows = {}
    for key,digest in jobs.items():
        row = json.loads((args.out/NAME/(key+".json")).read_bytes())
        require(row.pop("input")==digest and row.pop("policy")==FINGERPRINT,"Stale input")
        row.pop("answers")
        rows[key] = row
    print(Counter("invalid" if not r["valid"] else "active" if r["selected"] else "idle"
                  for r in rows.values()),flush=True)
    b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
