"""Join existing private writer and independent reader receipts offline by exact source IDs."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json

import draft_bundle_run as normalized
import draft_bundle_results as repaired
import personal_run as prior
from confirmation_results import require
from paired_jobs import b,local_client
from qamc import repair_authority as policy
from support_results import load

first = normalized.first
LOCK = b.fill.sha([normalized.LOCK,prior.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (policy.__file__,__file__)]])


def counts(cache,key,case,r,reader):
    prompt,v,records,_,ref = case
    slot = first.NAME+"/"+key
    draft = first.retry_writer(cache,slot+"/draft","Write-exclusion",first.wire(prompt,v,8192))
    links = normalized.read(cache,slot,v,records,draft)
    source = policy.sources(links)
    require(r["selected"]==len(source) and r["valid"]==(links is not None) and
            r["operations"]==[op for _,op,_ in links or []] and
            r["closed"]==(not policy.visible(v)) and r["new"]==len(source-policy.visible(v)),
            "Changed read")
    result = {}
    for arm in prior.ARMS[1:]:
        proposals = prior.review(cache,key,v,records,arm)
        require((proposals is not None)==reader["valid"][arm] and
                len(proposals or {})==reader["added"][arm],"Changed independent evidence")
        result[arm]=policy.agreement(links,proposals)
        require(policy.permitted(v,links,proposals)==bool(source and
                (not r["closed"] or result[arm]>=2)),"Authorization discrepancy")
    return result


def main(args):
    cases,jobs = first.prepare(args)
    cache = local_client(args.out)
    panel = repaired.merge(load("draft_link"),load("draft_bundle"))
    independent = load("personal")
    require(panel["version"]==normalized.LOCK and independent["version"]==prior.LOCK and
            set(jobs)==set(panel["rows"]),"Different parent")
    rows = {k:counts(cache,k,cases[k],panel["rows"][k],independent["rows"][k]) for k in sorted(jobs)}
    print(LOCK,len(rows))
    data = dict(version=LOCK,rows=rows)
    if args.save:
        b.fill.save(args.save,data)
    else:
        require(data==load("agreement"),"Unmatched receipt")


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("root","out","assets"):
        p.add_argument(name,type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
