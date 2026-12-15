"""Freeze post-draft permission and test with independent drafts, links and grades."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

from paired_jobs import b, wire, ask, validated, local_client, options, run_jobs, FINGERPRINT
from confirmation_results import require
from support_results import load
import agreement_collect as previous
import draft_bundle_results as recovered
from qamc import revision_scope as rule

first = previous.first
NAME = "revision-scope-1"
LOCK = b.fill.sha([previous.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                    for f in (rule.__file__,__file__)]])


def check(client,key,case,*,replay=False):
    system,view,records,_,ref = case
    slot = (first.NAME if replay else NAME)+"/"+key
    draft = first.retry_writer(client,slot+"/draft","Write-exclusion",wire(system,view,8192))
    links = previous.normalized.read(client,slot,view,records,draft)
    info = rule.audit(view,links)
    info.update(valid=links is not None,overlap=0)
    if info["closed"] and info["missing"]:
        if replay:
            selected = previous.prior.review(client,key,view,records,"linked")
        else:
            q,data = previous.prior.rule.inquiry(view,records,"linked")
            text = ask(client,slot+"/independent","Review",wire(q,data,4096))
            try:
                selected = previous.prior.rule.parse(data,text)
            except (ValueError,KeyError,TypeError):
                selected = None
        info["overlap"] = rule.permission.agreement(links,selected)
    info["edit"] = rule.authorize(info,info["overlap"])
    return info,draft,links


def evaluate(client,key,case):
    system,view,records,_,ref = case
    slot = NAME+"/"+key
    info,draft,links = check(client,key,case)
    texts = dict.fromkeys(first.ARMS,draft)
    if info["edit"]:
        for arm in sorted(first.ARMS[1:],key=lambda a:b.fill.sha([slot,a])):
            p,data = first.rule.project(view,records,draft,links,arm)
            texts[arm] = first.retry_writer(client,slot+"/revision","Write-exclusion",wire(p,data,8192))
    hashes = {a:b.fill.sha(t) for a,t in texts.items()}
    ratings = {}
    for a in sorted(first.ARMS,key=lambda a:b.fill.sha([slot,"grade",a])):
        if hashes[a] not in ratings:
            req = b.wires.judge_wire(ref,texts[a])
            ratings[hashes[a]] = validated(client,slot+"/grade","PersistJudge",req,
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
    require(None not in ratings.values(),"Missing score")
    return dict(info,answers=hashes,scores={a:ratings[v] for a,v in hashes.items()})


def main(args):
    cases,base = first.prepare(args)
    jobs = {k:b.fill.sha([LOCK,k,base[k]]) for k in sorted(base,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(sorted(jobs)),flush=True)
    if args.discovery:
        require(not args.live and not args.replay and args.save,"Offline only")
        cache = local_client(args.out)
        earlier = recovered.merge(load("draft_link"),load("draft_bundle"))["rows"]
        witnesses = load("agreement")["rows"]
        flags = {}
        for k in sorted(jobs):
            r = check(cache,k,cases[k],replay=True)[0]
            require(all(r[f]==earlier[k][f] for f in ("selected","valid","closed")) and
                    (not (r["closed"] and r["missing"]) or r["overlap"]==witnesses[k]["linked"]),
                    "Unmatched history")
            flags[k]=r
        print("Edit count",sum(r["edit"] for r in flags.values()))
        b.fill.save(args.save,dict(version=LOCK,rows=flags))
        return
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            row = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(row.pop("input")==digest and row.pop("policy")==FINGERPRINT,"Changed job")
            row.pop("answers")
            rows[k] = row
        print("Edits",Counter(r["edit"] for r in rows.values()))
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--discovery",action="store_true")
    p.add_argument("--save",type=Path)
    main(p.parse_args())
