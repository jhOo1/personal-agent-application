"""Read unmodified advice drafts with a reviewer who never sees role rankings."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import os
import json

import intent_run as trial
import intent_results
import profile_completion_run as completion
import profile_completion_results as complete
from paired_jobs import b, ask, options, wire, FINGERPRINT, run_jobs, local_client
from confirmation_results import require
from support_results import load
import need_gate as gate

NAME = "need-screen-1"
LOCK = b.fill.sha([trial.LOCK, FINGERPRINT, *[sha256(Path(f).read_bytes().replace(
    b"\r\n", b"\n")).hexdigest() for f in (__file__, gate.__file__)]])


def released(args, cache):
    modules = dict(frontier=trial.previous.prior, exception=trial.previous, completion=completion)
    ranks = load("priority")
    cases = {k:(t,s,ref) for k,t,s,ref in trial.previous.prior.sample.advice_cases(args.assets/"rp.zip")}
    for row in complete.reconstruct(load("profile_completion")):
        key = row["label"]
        vote = ranks.get(key)
        if not vote or not trial.policy.should_read(vote["action"], vote["order"], row["positions"], "first"):
            continue
        mod = modules[row["wave"]]
        task, records, ref = cases[key]
        c = mod.Fresh(cache)
        draft, meta = trial.previous.prior.advice.control(c, key, task, records)
        receipt = json.loads((args.out/mod.NAME/(key+".json")).read_bytes())
        ids = receipt["answers"]
        require(b.fill.sha(draft) == (ids[0] if isinstance(ids, list) else ids["v41"])
                and meta["action"] == vote["action"] and receipt["policy"] == FINGERPRINT,
                "Wrong released draft")
        yield key, (task, records, draft, ref, c)


def auxiliary(args, cache):
    cases,_ = trial.sampler.sample(args.assets/"rp.zip")
    require(trial.sampler.rank(cases) == trial.DIGEST, "Changed questions")
    for row in intent_results.prepare(load("intent"), load("intent_meta")):
        if not trial.policy.should_read(row["action"], row["order"], 1, "first"):
            continue
        key = row["label"]
        group, role, q, h = cases[key]
        task, records = trial.assignment(q,h)
        c = trial.Trial(cache, key)
        draft, meta = trial.previous.prior.advice.control(c,key,task,records)
        receipt = json.loads((args.out/trial.NAME/(key+".json")).read_bytes())
        require(b.fill.sha(draft) == receipt["answers"]["v41"] and meta["action"] == row["action"]
                and receipt["policy"] == FINGERPRINT and row["question"] == group, "Wrong auxiliary draft")
        yield key, (task, records, draft, trial.reference(q,h,role), c)


def screen(client, slot, body):
    require(b.fill.ACTIVE == gate.MODEL, "Unexpected reviewer deployment")
    req = wire(gate.PROMPT, body, 4096)
    for i in range(3):
        raw = ask(client, f"{slot}/need/{i}", "Review", req)
        try:
            return dict(need=gate.parse(raw, body), attempts=i+1)
        except ValueError:
            continue
    return dict(need=None, attempts=3)


def prepare(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    cache = local_client(args.out)
    sets = [dict(f(args,cache)) for f in (released,auxiliary)]
    require([len(d) for d in sets] == [124,108] and not set(sets[0]) & set(sets[1]), "Wrong eligibility")
    return sets[0] | sets[1]


def main(args):
    data = prepare(args)
    bodies = {k:gate.payload(*v[:3]) for k,v in data.items()}
    jobs = {k:b.fill.sha([LOCK,k,bodies[k]]) for k in sorted(data,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),len(jobs),flush=True)
    with patch.object(b.fill, "ACTIVE", gate.MODEL):
        run_jobs(args,NAME,jobs,lambda c,k:screen(c,NAME+"/"+k,bodies[k]))
    if args.save and args.replay:
        rows = {}
        for k,digest in jobs.items():
            row = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(row.pop("input") == digest and row.pop("policy") == FINGERPRINT, "Wrong receipt")
            rows[k] = row
        b.fill.save(args.save,dict(version=LOCK,inputs=b.fill.sha(jobs),rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
