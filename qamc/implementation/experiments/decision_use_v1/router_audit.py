"""Rebuild mutually exclusive review decisions and compare requests to the original receipts."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path

import bound_check_run as personal
import judgment_run as checks
import revision_archive as archive
from paired_jobs import b,ask,encode,local_client,wire,FINGERPRINT
from confirmation_results import require
from support_results import load
from qamc import repair_router as rule

LOCK = b.fill.sha([personal.LOCK,checks.LOCK,*[sha256(Path(p).read_bytes().replace(
    b"\r\n",b"\n")).hexdigest() for p in (__file__,rule.__file__)]])
general = checks.trial
claim = rule.judgment


def verified_read(c,slot,record,private):
    q,r,d,p,link=record
    path,pair=rule.review(q,r,d,p,link,private=private)
    require(path=="check" and pair==claim.review(q,r,d,link,private),"Changed check request")
    raw=ask(c,slot+"/read","Review",wire(*pair,4096))
    try:
        return claim.locate(d,raw)
    except (ValueError,TypeError):
        return None


def drafts(args):
    os.environ["TIKTOKEN_CACHE_DIR"]=str(args.root/"token-cache")
    cache=local_client(args.out)
    require(cache.api is None,"Offline cache required")
    original=archive.origins()
    facts=load("bound_check")["rows"]
    previous={k:r for t in claim.TOPICS for k,r in load("judgment_"+t)["rows"].items()}
    require(len(facts)==180 and len(previous)==293,"Different reviews")
    seen=set()
    cases={}
    for key,task,h,ref in general.authority.assignments(args.root,args.assets):
        if key.startswith("rp/"):
            continue
        k=key.split("/")[-1]
        require(k not in seen,"Duplicate draw")
        seen.add(k)
        system,v=general.replay_input(cache,key,task,h)
        props=[]
        if rule.draft_link.personal_links.candidate(v,h):
            reader=general.LocalReferences(cache,key)
            props=encode(reader,key,task,h)[1]
        concern=None
        if claim.basis.eligible(v,h):
            token=b.fill.sha([task,h])[:24]
            r=json.loads((args.out/general.READ/(token+".json")).read_bytes())
            require(r["policy"]==FINGERPRINT and r["input"]==b.fill.sha([general.LOCK,token,(task,h)]),
                    "Unmatched decision")
            concern=r["link"]
        path=rule.route(v,h,props,concern)
        # The ledgers below only verify eligibility after independent routing.
        require(path==("personal" if k in facts else "check" if k in previous else "keep"),
                "Changed review path "+k)
        if path=="keep":
            continue
        draft,rating=archive.retrieve(cache,args.out,k,(system,v,h,None,ref),original[k])
        if k in facts:
            require(rating==facts[k]["scores"]["draft"],"Different initial personal grade")
        if k in previous:
            require(rating==previous[k]["before"],"Different initial check grade")
        cases[k]=(path,(v,h,draft,props,concern),rating,ref)
    require(len(seen)==1246 and cases.keys()==facts.keys()|previous.keys(),"Missing entries")
    return cases,facts,previous


def replay(args):
    cases,facts,previous=drafts(args)
    cache=local_client(args.out)
    counts=Counter()
    targets={}
    for k,(path,case,rating,ref) in cases.items():
        v,h,draft,props,link=case
        counts[path]+=1
        if path=="personal":
            chosen,pair=rule.review(*case)
            require(chosen==path and pair==personal.prior.rule.inquiry(v,h,draft,"participant"),
                    "Different review assignment")
            slot=personal.NAME+"/"+k
            links=personal.prior.read(cache,slot,v,h,draft,"participant")
            info=personal.rule.scope.audit(v,links)
            witness=personal.prior.witness(cache,slot,v,h) if info["closed"] and info["missing"] else None
            change=rule.edit(*case,corrections=links,witness=witness)
            check,specs=personal.conditions(v,h,draft,links,witness)
            require(check==facts[k]["info"] and (wire(*change,8192) if change else None)==specs.get("bound"),
                    "Different authorization")
            if change:
                target=personal.prior.source.rev.first.retry_writer(cache,slot+"/edit","Write-exclusion",
                                                                    wire(*change,8192))
            match=json.loads((args.out/personal.NAME/(k+".json")).read_bytes())["answers"]["bound"]
        else:
            name=checks.NAME+"-"+link["test"]
            slot=name+"/"+k
            authorized=verified_read(cache,slot,case,True)
            require(authorized is previous[k]["flags"]["private"],"Different reviewer decision")
            change=rule.edit(*case,authorized=authorized)
            require(change==claim.project(v,h,draft,link,authorized),"Changed public input")
            if change:
                require(set(change[1])=={"assignment","focus","check","draft"},"Unexpected disclosure")
                target=general.retry_writer(cache,slot+"/edit","Write-exclusion",wire(*change,8192))
                match=json.loads((args.out/name/(k+".json")).read_bytes())["answer"]
        if change:
            require(b.fill.sha(target)==match,"Changed answer")
            counts[path+"_edits"]+=1
            counts[path+"_changed"]+=int(target!=draft)
            targets[k]=path
        elif path=="personal":
            require(match==b.fill.sha(draft),"Different fallback")
    return dict(lock=LOCK,counts=dict(counts),assignments=dict(sorted(targets.items())))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("root","out","assets"):
        p.add_argument(arg,type=Path)
    p.add_argument("--save",type=Path)
    args=p.parse_args()
    result=replay(args)
    print(result["lock"],result["counts"])
    if args.save:
        b.fill.save(args.save,result)
    else:
        require(result==load("router_audit"),"Changed routing")
