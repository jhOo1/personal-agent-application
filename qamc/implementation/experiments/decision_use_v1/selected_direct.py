"""Test the already specified direct writer after selection on two separate panels."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import advice
import intent_run as trial
import priority_results as priority
import profile_pairs
from confirmation_results import require
from paired_jobs import b, FINGERPRINT, options, run_jobs
from routing_check import advice_cases
from soft_recovery import retry_writer
from support_results import load

NAME = "selected-direct-1"
fill = b.fill


def panels():
    original, eligible = priority.project(priority.complete.reconstruct(load("profile_completion")),
                                           load("priority"), "both")
    changed = load("unified")["rows"]
    require(not set(eligible).intersection(changed), "General edits overlap selected records")
    official = {r["label"]: dict(question=r["question"], positions=r["positions"],
                anchor=changed[r["label"]]["scores"] if r["label"] in changed else r["scores"]["one_record"],
                eligible=r["label"] in eligible, linked=r["changed"], wave=r["wave"]) for r in original}
    balanced = {r["label"]:dict(question=r["question"], positions=1, anchor=r["scores"]["strict"],
                eligible=trial.policy.should_read(r["action"],r["order"],1),
                linked=bool(r["groups"]["strict"]), wave="intent") for r in load("intent")["rows"]}
    for panel, target in ((official,(600,185,42,34,470)), (balanced,(240,40,20,15,204))):
        selected = [r for r in panel.values() if r["eligible"]]
        require((len(panel), len({r["question"] for r in panel.values()}), len(selected),
                 sum(r["linked"] for r in selected),sum(r["anchor"]["Macro"] for r in panel.values()))
                == target, "Different comparison panel")
    return {"release":official, "balanced":balanced}


def prior_hash(out, key, row):
    name, arm = {"completion":("bounded-history-panel-v1", -1),
                 "frontier":(trial.previous.prior.NAME, "support" if row["linked"] else "v41"),
                 "exception":(trial.previous.NAME,"one_record"),
                 "intent":(trial.NAME,"strict")}[row["wave"]]
    old = json.loads((out/name/(key+".json")).read_bytes())
    require(old["policy"]==FINGERPRINT, "Old receipt fingerprint")
    if name == "bounded-history-panel-v1":
        require(old["changed"] == row["linked"], "Wrong completion arm")
    else:
        require(old["scores"][arm] == row["anchor"], "Mismatched old score")
    return old["answers"][arm]


def prepare(args):
    main = {k:(t,h,r) for k,t,h,r in advice_cases(args.assets/"rp.zip")}
    pool, _ = trial.sampler.sample(args.assets/"rp.zip")
    require(trial.sampler.rank(pool)==trial.DIGEST, "Changed balanced draw")
    inputs = {}
    for panel, group in panels().items():
        for k, r in group.items():
            if not r["eligible"]:
                continue
            if panel=="release":
                task, history, ref = main[k]
            else:
                q, role, text, preference = pool[k]
                require(q == r["question"],"Question drift")
                task, history = trial.assignment(text,preference)
                ref = trial.reference(text,preference,role)
            request = profile_pairs.direct_requests(task,history)["direct_decisive"]
            require(len(history)==1 and isinstance(ref["persona"],str), "Expected a single profile")
            require(k not in inputs, "Repeated key")
            inputs[k] = (request, ref, prior_hash(args.out,k,r), r["anchor"])
    require(Counter(k.rsplit("-",1)[0] for k in inputs if "-" in k) ==
            {"explicit-single":21, "implicit-single":21}, "Unexpected single splits")
    return inputs


def execute(client,key,case,assets):
    request,ref,old_hash,prior = case
    answer = retry_writer(client, NAME+"/write/"+key, "Write-exclusion", request)
    require(bool(answer.strip()),"Missing response")
    same = fill.sha(answer) == old_hash
    score = prior if same else advice.grade(ref,answer,assets,trial.Trial(client,NAME+"/grade/"+key))
    require(all(type(score[f]) is int and 0<=score[f]<=5 for f in advice.FIELDS)
            and score["Micro"]==score["Macro"] in (0,1), "Incomplete score")
    return dict(request=fill.sha(request),answer=fill.sha(answer),same=same,grade=score)


def main(args):
    inputs = prepare(args)
    require(fill.ACTIVE=="qwen3.8-flash-next","Unexpected model")
    lock = fill.sha([fill.ACTIVE, *[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                    for f in (__file__,advice.__file__,profile_pairs.__file__)]])
    jobs = {k:fill.sha([lock,k,inputs[k]]) for k in sorted(inputs)}
    print(lock,fill.sha(jobs),len(jobs),flush=True)
    run_jobs(args,NAME,jobs,lambda c,k:execute(c,k,inputs[k],args.assets))
    if args.replay and args.save:
        result = {}
        for k, stamp in jobs.items():
            reply = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(reply.pop("policy")==FINGERPRINT and reply.pop("input")==stamp,"Stale result")
            result[k]=reply
        fill.save(args.save,dict(version=lock,roster=fill.sha(jobs),rows=result))


if __name__=="__main__":
    p=options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
