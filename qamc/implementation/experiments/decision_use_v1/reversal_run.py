"""Compare writer-visible requests when only a belief's direction changes."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from pathlib import Path
import json

import independent_run as original
from paired_jobs import b, wire, options, validated, run_jobs, FINGERPRINT, base
from qamc import public_check as policy
import reversal_cases as cases
from confirmation_results import require

NAME = "reversed-view-1"
LOCK = b.fill.sha([original.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    for f in (policy.__file__,cases.__file__,__file__)]])
ARMS = ("record_first","task_first")
SIDES = ("left","right","unrelated")


def read(client,prefix,req,parse):
    try:
        return validated(client,prefix,"Ground",req,parse),False
    except ValueError as exc:
        if str(exc) != "Invalid Ground after 3 attempts":
            raise
        return None,True


def compare(client,label,t,opinions):
    view = dict(assignment=t,decisions=[dict(index=0,kind="independent",anchor=t["query"],evidence=[])])
    prompt = base.WRITE
    item, bad = read(client,NAME+"/"+label,wire(policy.ASK,t,4096),partial(policy.issue,t))
    groups = {b.fill.sha(wire(prompt,view,8192)):0}
    outcome = {a:{} for a in ARMS}
    pos = int(label)%2
    for j in sorted(range(len(SIDES)),key=lambda j:b.fill.sha([NAME,label,j])):
        h = [dict(memory_id="M"+str(i),text=opinions[j] if i==pos else cases.BACKGROUND) for i in range(2)]
        for name in sorted(ARMS, key=lambda n:b.fill.sha([n,label,j])):
            link, invalid = None,False
            token = NAME+"/"+b.fill.sha([label,j,name])[:16]
            if name=="record_first":
                spec = wire(*policy.guard.inquiry(t,h),4096)
                link,invalid = read(client,token,spec,partial(policy.guard.parse,t,h))
                pair = policy.guard.project(prompt,view,h,link)
            else:
                if item is not None:
                    spec = wire(*policy.inquiry(t,h,item),4096)
                    link,invalid = read(client,token,spec,partial(policy.use,t,h,item))
                pair = policy.project(prompt,view,h,item,link)
            supplied = wire(*pair,8192)
            require(pair[1]["assignment"]==t and pair[1]["decisions"] == view["decisions"],
                    "Underlying task changed")
            if link:
                copy = policy.guard.project(prompt,view,[r for r in h if r["memory_id"]!=link["source"]],link)
                require(copy==(prompt,view), "Check survived removal")
            digest = b.fill.sha(supplied)
            outcome[name][SIDES[j]] = dict(request=groups.setdefault(digest,len(groups)),
                test=link["test"] if link else None, correct_source=bool(link and link["source"]==h[pos]["memory_id"]),
                invalid=invalid or (bad and name=="task_first"))
    return dict(reads=outcome,public=item["test"] if item else None, public_invalid=bad)


def main(args):
    data = {f"{i:02d}":(dict(query=q,facts=[],current_context=""),(a,b_,cases.UNRELATED))
            for i,(q,a,b_,_) in enumerate(cases.CASES)}
    jobs = {k:b.fill.sha([LOCK,k,r]) for k,r in data.items()}
    print(LOCK, len(data), "matched triples", flush=True)
    run_jobs(args,NAME,jobs,lambda c,k:compare(c,k,*data[k]))
    if args.live or args.replay:
        rows = {}
        for k,d in jobs.items():
            r = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r["policy"]==FINGERPRINT and r["input"]==d, "Stale trial")
            rows[k] = {key:r[key] for key in ("reads","public","public_invalid")}
        if args.save:
            b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--save",type=Path)
    main(p.parse_args())
