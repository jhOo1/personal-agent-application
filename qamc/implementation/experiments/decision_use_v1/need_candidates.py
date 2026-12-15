"""Complete the optional-prompt control. All policies share the same drafts and candidates."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from paired_jobs import options, run_jobs, FINGERPRINT, b
from confirmation_results import require
from support_results import load
import need_run as parent
import role_instruction_run as direct

NAME = "need-optional-1"
LOCK = b.fill.sha([parent.LOCK, direct.LOCK, sha256(Path(__file__).read_bytes().replace(
    b"\r\n",b"\n")).hexdigest()])


def optional(c, key, task, records):
    compiler = parent.trial.previous.prior.support
    packet = compiler.compile_policy(c, key, task, records)[1]
    prompt,view = compiler.action.writer(packet,"use")
    return direct.alternatives(prompt, view, records)["optional"]


def missing(args):
    data = parent.prepare(args)
    known = set(load("role_instruction")["rows"]) | set(load("advice_review")["rows"])
    require(len(known)==65 and known <= data.keys(), "Wrong existing pool")
    jobs = {}
    for key,(task, records, draft, ref, c) in data.items():
        if key in known:
            continue
        req = optional(c, key, task, records)
        jobs[key] = req, ref, draft
    require(len(jobs)==167, "Count drift")
    return jobs


def evaluate(client,key,case,assets):
    req,ref,draft = case
    slot = NAME+"/"+key
    trial = parent.trial
    answer = trial.retry_writer(client, slot+"/write","Write-exclusion",req)
    require(answer.strip(),"Empty answer")
    changed = answer!=draft
    scores = trial.previous.prior.advice.grade(
        ref,answer,assets,trial.Trial(client,slot+"/grade")) if changed else None
    require(not changed or None not in scores.values(),"Missing grade")
    return dict(answer=b.fill.sha(answer),changed=changed,scores=scores)


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    args = p.parse_args()
    data = missing(args)
    jobs = {k:b.fill.sha([LOCK,k,data[k]]) for k in sorted(data,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),len(jobs),flush=True)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,data[k],args.assets))
    if args.save and args.replay:
        rows = {}
        for k,h in jobs.items():
            row = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(row.pop("policy")==FINGERPRINT and row.pop("input")==h,"Changed receipt")
            rows[k] = row["scores"]
        b.fill.save(args.save,dict(version=LOCK,inputs=b.fill.sha(jobs),rows=rows))
