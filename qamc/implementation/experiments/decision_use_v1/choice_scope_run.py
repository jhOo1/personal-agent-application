"""Re-read a personal choice with and without other clauses, keeping the writer fixed."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import disputed_run as prev
import disputed_results as verified
import choice_scope as scope
from paired_jobs import b, options, run_jobs, validated, FINGERPRINT
from confirmation_results import require
from support_results import load

NAME = "choice-scope-1"
LOCK = b.fill.sha([prev.LOCK, *[sha256(Path(path).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                               for path in (__file__,scope.__file__)]])


def screen(args):
    cases, roster = prev.screen(args)
    require(prev.LOCK == verified.VERSION and b.fill.sha(roster) == verified.ROSTER, "Changed panel")
    parent = load("disputed")
    require(verified.report(parent) == load("disputed_stats"), "Missing comparison")
    positions = {k:v for k,v in cases.items() if scope.candidates(v[0])}
    jobs = {k:b.fill.sha([LOCK,k,roster[k],parent["rows"][k]])
            for k in sorted(positions,key=lambda k:b.fill.sha([NAME,k]))}
    print(LOCK,b.fill.sha(jobs),len(jobs),"eligible decisions",flush=True)
    return positions,jobs,parent["rows"]


def execute(client, tag, case, prior):
    conflict, group, draft, grade, ref, key = case
    arms = {}
    for arm in sorted(scope.ARMS,key=lambda a:b.fill.sha([NAME,tag,a])):
        result = scope.read(client, NAME+"/"+key, conflict, arm)
        req = conflict.project(result["allowed"])
        token = b.fill.sha(req)
        result["input"] = token
        # Identical requests share an exact writer draw, including the earlier controls.
        # The policy keeps its incumbent if the new read produces no authorized use.
        slot = prev.NAME+"/"+key
        text = prev.retry_writer(client,slot+"/writer","Write-exclusion",req)
        require(text.strip(), "Empty writer result")
        digest = b.fill.sha(text)
        result["answer"] = digest
        match = next((a for a,v in prior["inputs"].items() if v == token), None)
        require(match is None or prior["hashes"][match] == digest,"Mismatched redraw")
        if group == "paired":
            value = prev.design.decode(text,prev.design.RESPONSES)
        else:
            value = grade if text == draft else validated(client, slot+"/grade", "PersistJudge",
                    b.wires.judge_wire(ref,text),
                    lambda raw:b.settle.checked_score(ref["track"],b.wires.parse_rating(ref,raw)))
        result["outcome"] = value
        arms[arm] = result
    return dict(parent=prior["hashes"]["incumbent"], eligible=scope.candidates(conflict),
                conditions=arms)


def main(args):
    cases,jobs,prior = screen(args)
    run_jobs(args,NAME,jobs,lambda client,k:execute(client,k,cases[k],prior[k]))
    if args.save and (args.replay or args.live):
        rows = {}
        for key, token in jobs.items():
            entry = json.loads((args.out/NAME/(key+".json")).read_bytes())
            require(entry.pop("input") == token and entry.pop("policy") == FINGERPRINT, "Changed job")
            rows[key] = entry
        b.fill.save(args.save, dict(version=LOCK, roster=b.fill.sha(jobs),rows=rows))


if __name__=="__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
