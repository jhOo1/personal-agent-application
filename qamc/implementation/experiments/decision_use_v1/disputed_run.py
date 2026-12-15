"""Replay complete panels, then rerun only the unresolved decisions and controls."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path

import controller_audit as audit
import disputed_use as policy
import split_run as split
import split_design as design
from support_results import load
from confirmation_results import require
from paired_jobs import b, options, local_client, FINGERPRINT, run_jobs, validated
from soft_recovery import retry_writer

NAME = "resolve-use-1"
LOCK = b.fill.sha([split.LOCK, FINGERPRINT, *[
    sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in
    (__file__, policy.__file__, policy.binding.__file__)]])
ARMS = ("empty", "all", "verified")


def screen(args):
    os.environ["TIKTOKEN_CACHE_DIR"] = str(args.root.resolve()/"token-cache")
    require(b.fill.ACTIVE == split.MODEL, "Wrong backend")
    cache = local_client(args.out)
    require(cache.api is None, "Offline screen only")
    cases, counts = {}, Counter()
    split_data = load("split_answers")["rows"]
    seen = set()

    def consider(reader, key, tag, task, records, group, ref):
        require(tag not in seen, "Repeated presentation")
        seen.add(tag)
        counts[group] += 1
        spec, conflict = policy.prepare(reader, key, task, records, policy.original.Incumbent())
        if not conflict:
            return
        counts[group+"_conflict"] += 1
        if group == "paired":
            draft = retry_writer(reader, "compose/"+key, "Write-exclusion", spec.writer)
            require(b.fill.sha(draft) == split_data[tag]["hashes"]["draft"], "Wrong old booking")
            grade = None
            review_id = key
        elif group == "history":
            sys = spec.writer["messages"][0]["content"]
            draft, grade = audit.trial.archive.retrieve(
                reader, args.out, tag, (sys,spec.view,records,None,ref), origins[tag])
            review_id = tag
        else:
            raise ValueError("Unexpected advice conflict")
        step = policy.original.review(reader, review_id, spec, records, draft)
        if step.editor or step.invalid:
            counts[group+("_held" if step.editor else "_invalid")] += 1
            return
        if group == "paired":
            require(b.fill.sha(draft) == split_data[tag]["hashes"]["candidate"], "Different output")
        cases[tag] = (conflict, group, draft, grade, ref, key)
        counts[group+"_eligible"] += 1

    for key, (task, records, _, tag) in split.roster().items():
        consider(split.Fresh(cache,key+"/candidate"),key,tag,task,records,"paired",None)
    b.fill.bridges(args.root.resolve())
    origins = audit.trial.archive.origins()
    for key,task,records,ref in audit.trial.general.authority.assignments(args.root,args.assets):
        group = "advice" if key.startswith("rp/") else "history"
        consider(cache,key,key.split("/")[-1],task,records,group,ref)
    require(dict(counts)==dict(history=1246, advice=52, paired=192, history_conflict=20,
            history_held=3, history_invalid=2, history_eligible=15, paired_conflict=5,
            paired_held=1, paired_eligible=4), "Unexpected eligibility")
    jobs = {k: b.fill.sha([LOCK,k,vars(cases[k][0]),*cases[k][1:]])
            for k in sorted(cases, key=lambda tag:b.fill.sha([NAME,tag]))}
    print(LOCK,b.fill.sha(jobs),dict(counts),flush=True)
    return cases, jobs


def run(client, tag, case):
    conflict, group, draft, grade, ref, key = case
    slot = NAME+"/"+key
    pairs, invalid = policy.authorize(client, slot, conflict)
    accepted = [i for i,_ in pairs]
    # One shared review and one fresh writer request per counterfactual arm.
    wires = {"empty": conflict.project([]),
             "all": conflict.project(range(len(conflict.links))),
             "verified": conflict.project(accepted)}
    requests = {b.fill.sha(w): w for w in wires.values()}
    generated = {}
    for token in sorted(requests, key=lambda h:b.fill.sha([tag,"generate",h])):
        text = retry_writer(client, slot+"/writer", "Write-exclusion", requests[token])
        require(bool(text.strip()), "Empty answer")
        generated[token] = text
    texts = {"incumbent":draft, **{a:generated[b.fill.sha(w)] for a,w in wires.items()}}
    texts["policy"] = texts["verified"] if pairs else draft
    hashes = {a:b.fill.sha(t) for a,t in texts.items()}
    result = dict(group=group, inputs={a:b.fill.sha(w) for a,w in wires.items()},
                  links=len(conflict.links), restored=len(pairs), invalid=invalid, hashes=hashes)
    if group == "paired":
        result["codes"] = {a:design.decode(t,design.RESPONSES) for a,t in texts.items()}
    else:
        scores = {b.fill.sha(draft):grade}
        for digest in sorted(set(hashes.values())-scores.keys(),key=lambda h:b.fill.sha([tag,"grade",h])):
            text = next(t for a,t in texts.items() if hashes[a]==digest)
            scores[digest] = validated(client, slot+"/grade","PersistJudge",
                b.wires.judge_wire(ref,text),
                lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
        result["scores"] = {a:scores[h] for a,h in hashes.items()}
    return result


def main(args):
    cases, jobs = screen(args)
    run_jobs(args, NAME, jobs, lambda c,k:run(c,k,cases[k]))
    if args.save and (args.live or args.replay):
        rows = {}
        for key, token in jobs.items():
            row = json.loads((args.out/NAME/(key+".json")).read_bytes())
            require(row.pop("input")==token and row.pop("policy")==FINGERPRINT, "Mismatched receipt")
            rows[key]=row
        b.fill.save(args.save, dict(version=LOCK, roster=b.fill.sha(jobs), rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets", type=Path)
    p.add_argument("--save", type=Path)
    main(p.parse_args())
