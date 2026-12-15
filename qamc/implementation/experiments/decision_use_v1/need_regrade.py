"""Secondary grader on the same original and compiler-with-fallback candidate in all reachable cells."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from paired_jobs import b, local_client, options, run_jobs
import need_pairs as parent
from need_budget import heldout, require, INPUTS, validate_single
from support_results import load

MODEL="deepseek-flash"
NAME="need-held-1-regrade-"+MODEL
LOCK=b.fill.sha([parent.LOCK,MODEL,sha256(Path(__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()])


def prepare(args):
    cases,metadata,targets,jobs=parent.prepare(args)
    ledger=load("need_paired")
    rows=heldout(ledger)
    require(parent.report(args,cases,metadata,jobs)==ledger, "Changed pairs")
    hashes=load("need_receipts")["answers"]
    client=local_client(args.out)
    data={}
    for r in rows:
        k=r["key"]
        if k not in targets:
            continue
        item,body,repair=targets[k]
        _,role,q,m=item
        t,h=parent.trial.assignment(q,m)
        reqs,_=parent.candidates(client,k,t,h,repair)
        a="existing" if r["linked"] else "optional"
        proposed=parent.trial.retry_writer(client,parent.NAME+"/"+k+"/writer/"+a,
                                            "Write-exclusion",reqs[a])
        require((b.fill.sha(body["draft"]),b.fill.sha(proposed))==(hashes[k]["base"],hashes[k][a]),
                "Inconsistent answer")
        data[k]=(parent.trial.reference(q,m,role),dict(base=body["draft"],rescue=proposed))
    require(len(data)==170,"Incomplete counterfactuals")
    return data


def main(args):
    data=prepare(args)
    jobs={k:b.fill.sha([LOCK,k,data[k]]) for k in sorted(data,key=lambda k:b.fill.sha([NAME,k]))}
    def run(c,key):
        ref,drafts=data[key]
        require(b.fill.ACTIVE==MODEL,"Wrong judge")
        scores=parent.strength.grade(c,NAME+"/"+key,ref,drafts,args.assets,{})
        for score in scores.values():
            validate_single(score)
        return dict(model=MODEL,answers={a:b.fill.sha(s) for a,s in drafts.items()},scores=scores)
    print(NAME,LOCK,b.fill.sha(jobs),len(jobs),flush=True)
    with patch.object(b.fill,"ACTIVE",MODEL):
        run_jobs(args,NAME,jobs,run)
    if args.replay and args.save:
        rows={}
        for key,digest in jobs.items():
            raw=parent.pool.read(args.out/NAME,key,digest)
            require(raw.pop("model")==MODEL,"Changed judge")
            rows[key]=raw
        b.fill.save(args.save,dict(version=LOCK,pairs=INPUTS,model=MODEL,inputs=b.fill.sha(jobs),rows=rows))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
