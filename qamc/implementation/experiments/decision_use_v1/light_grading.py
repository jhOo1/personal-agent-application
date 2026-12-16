"""Regrade only unseen texts for the new single-preference writer. Never generate."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import json

import unified_grading_run as old
import unified_grading_results as summary
import selected_direct as light
from confirmation_results import require
from paired_jobs import local_client,options
from support_results import load

fill=light.fill
NAME="light-judge-1"
original_grade=old.run.advice.grade


def grade_with_recovery(ref,text,assets,client):
    """Replay both exhausted caps before one fresh attempt with the identical rubric."""
    try:
        return original_grade(ref,text,assets,client)
    except fill.Interrupted as error:
        if not str(error).startswith("Truncated"):
            raise

    class Retry:
        def ask(self,slot,stage,req):
            return client.ask("repeat-after-caps/"+slot,stage,req)

    return original_grade(ref,text,assets,Retry())


def prepare(args):
    prior=old.prepare(args)
    require(fill.sha(prior)=="b4924ea1b91f57423c5fb5622c4efba0af0b5708cbdf4d4ca230ed4c46235bd4","Wrong old roster")
    assign={k:(q,h,ref) for k,q,h,ref in old.advice_cases(args.assets/"rp.zip")}
    selected=load("selected_direct")
    require(fill.sha(selected)==load("selected_direct_stats")["ledger"],"Wrong direct outputs")
    rows,base,routes=summary.recover()
    cache=local_client(args.out)
    missing={}
    reused={}
    selected_ids=set(selected["rows"])&set(assign)
    for key in sorted(selected_ids):
        task,mem,ref=assign[key]
        row=next(r for r in rows if r["label"]==key)
        raw=selected["rows"][key]
        req=light.profile_pairs.direct_requests(task,mem)["direct_decisive"]
        require(fill.sha(req)==raw["request"],"Unmatched light request")
        direct=light.retry_writer(cache,light.NAME+"/write/"+key,"Write-exclusion",req)
        require(fill.sha(direct)==raw["answer"],"Unmatched answer")
        if key not in routes:
            mod=dict(frontier=old.second.prior,exception=old.second,completion=old.completion)[row["wave"]]
            receipt=json.loads((args.out/mod.NAME/(key+".json")).read_bytes())
            original,_=old.run.advice.control(mod.Fresh(cache),key,task,mem)
            hashes=receipt["answers"]
            require(fill.sha(original)==(hashes[0] if isinstance(hashes,list) else hashes["v41"]),"Wrong original")
            missing[key+"_v41"]=(ref,original)
        else:
            require(routes[key]=="specialist" and prior[key+"_candidate"][0]==ref,"Different question")
        match=next((arm for arm in ("candidate","v41") if prior.get(key+"_"+arm)==(ref,direct)),None)
        if match:
            reused[key]=match
        else:
            missing[key+"_candidate"]=(ref,direct)
    require(len(selected_ids)==42 and len(missing)+len(reused)==50,"Bad subset")
    return missing,reused


def main(args):
    missing,reused=prepare(args)
    require(fill.sha(missing)=="a48751e6f625ea506cf00dd4c961d8e767c6f8f1cc290c136810b590fcca111a",
            "Unexpected fixed-answer digest")
    print("Pending unique grades per judge",len(missing),fill.sha(missing),flush=True)
    with patch.object(old,"NAME",NAME), patch.object(old.run.advice,"grade",grade_with_recovery):
        results={model:old.grade(args,model,missing) for model in old.MODELS}
    if args.save and args.replay:
        fill.save(args.save,dict(source=fill.sha(missing),reused=reused,grades=results))


if __name__=="__main__":
    parser=options(ArgumentParser(description=__doc__))
    parser.add_argument("assets",type=Path)
    parser.add_argument("--save",type=Path)
    main(parser.parse_args())
