"""Paired advice and persistent use, with a separate unused-question sample."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import common_run as parent
import common_sample as sample
from paired_jobs import b, wire, ask, run_jobs, options, validated, FINGERPRINT
from confirmation_results import require
from qamc import shared_consent as rule

NAME = "shared-consent-1"
SAMPLE = "155ddeccda50bb44d072af8eb2ded52138a20a74540c513c37ba88bc811141ab"
LOCK = b.fill.sha([parent.LOCK,SAMPLE,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                   for f in (rule.__file__,sample.__file__,__file__)]])
TESTS = ("direct","counter")


class Scope:
    def __init__(self,client,label):
        self.client,self.scope = client,NAME+"/"+label+"/"

    def ask(self,key,stage,req):
        return self.client.ask(self.scope+key,stage,req)


def prepare(args):
    roster,_ = parent.prepare(args)
    control = sample.sample(args.assets/"rp.zip")
    require(len(control)==21 and sample.rank(control)==SAMPLE,"Changed extra sample")
    for label,(task,h,ref) in control.items():
        require(parent.full.policy.branch(task,h)=="compile" and
                set(task)=={"query","current_context","facts"} and
                all(set(s)=={"memory_id","text"} for s in h),"Private input or wrong route")
        sample.rpe.figure14_wire(ref,"dry",args.assets/"mgen_evaluator.tex")
        roster["additional_"+label] = task,h,ref
    jobs = {k:b.fill.sha([LOCK,k,roster[k]]) for k in sorted(roster,key=lambda x:b.fill.sha([NAME,x]))}
    print(LOCK,b.fill.sha(sorted(jobs)),flush=True)
    return roster,jobs


def choices(client,label,view,records):
    task = view["assignment"]
    specs = dict.fromkeys(("repeat",*TESTS),view)
    eligible = rule.base.eligible(view)
    shared = ""
    state = "ineligible"
    if eligible:
        slot = NAME if label.startswith("additional_") else parent.NAME
        raw = ask(client,slot+"/shared","Common",wire(rule.base.SHARED,task,4096))
        try:
            shared = rule.base.group(task,raw)
            state = "other" if not shared else "shared"
        except (TypeError,ValueError):
            state = "invalid"
    decisions = {}
    for test in sorted(TESTS,key=lambda t:b.fill.sha([NAME,label,t])):
        mode,ids = state,set()
        if shared:
            prompt,data = rule.inquiry(task,records,shared,test)
            raw = ask(client,NAME+"/"+label+"/screen","Common",wire(prompt,data,8192))
            try:
                mode,ids = rule.parse(data,raw)
            except (TypeError,ValueError):
                mode = "invalid"
            specs[test] = rule.project(view,records,shared,mode,ids)
        decisions[test] = dict(mode=mode,kept=len(ids),changed=specs[test]!=view)
    return specs,dict(screen=state,decisions=decisions,same=specs["direct"]==specs["counter"])


def evaluate(client,label,case,assets):
    new = label.startswith("additional_")
    scope = Scope(client,label)
    if new:
        task,records,ref = case
        key = b.fill.sha([task,records])[:16]
        system,view = parent.full.policy.general(scope,key,task,records)
    else:
        system,view,records,ref = case
    specs,row = choices(client,label,view,records)
    if not new and not any(x["changed"] for x in row["decisions"].values()):
        return dict(row,answers={},scores={})
    answers,requests = {},{}
    for arm in sorted(specs,key=lambda t:b.fill.sha([NAME,label,"writer",t])):
        req = wire(system,specs[arm],8192)
        nonce = b.fill.sha(req)
        if nonce not in requests:
            requests[nonce] = parent.retry_writer(scope,"write","Write-exclusion",req)
        answers[arm] = requests[nonce]
    if new:
        answers["v41"] = parent.full.advice.control(scope,key,task,records)[0]
        row["size"] = len(records)
    hashes = {a:b.fill.sha(t) for a,t in answers.items()}
    scores = {}
    for a in sorted(answers,key=lambda t:b.fill.sha([NAME,label,"grade",t])):
        if hashes[a] in scores:
            continue
        if new or label.startswith("rp_"):
            g = parent.full.advice.grade(ref,answers[a],assets,scope)
            require(None not in g.values(),"Incomplete advice grade")
        else:
            g = validated(scope,"score","PersistJudge",b.wires.judge_wire(ref,answers[a]),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
        scores[hashes[a]] = g
    return dict(row,answers=hashes,scores={a:scores[h] for a,h in hashes.items()})


def main(args):
    cases,jobs = prepare(args)
    run_jobs(args,NAME,jobs,lambda c,k:evaluate(c,k,cases[k],args.assets))
    if args.save and (args.live or args.replay):
        rows = {}
        for k,digest in jobs.items():
            r = json.loads((args.out/NAME/(k+".json")).read_bytes())
            require(r.pop("input")==digest and r.pop("policy")==FINGERPRINT,"Stale scores")
            r.pop("answers")
            rows[k] = r
        b.fill.save(args.save,dict(version=LOCK,rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
