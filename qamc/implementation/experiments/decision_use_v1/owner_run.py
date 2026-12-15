"""Replicate the original inquiry on all personally anchored decisions and compare both gates."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json

import inquiry_format_run as repair
from paired_jobs import b, local_client, run_jobs, options, FINGERPRINT
from confirmation_results import TRACKS, require
from support_results import load
from qamc import decision_owner as rule

trial = repair.first
NAME = "owner-1"
LOCK = b.fill.sha([repair.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (rule.__file__, __file__)]])


def prepare(args):
    cases, keys = trial.prior.prepare(args)
    eligible = {k for k, c in cases.items() if rule.candidates(c[1])}
    require(not any(k.startswith("rp_") for k in eligible)
            and [sum(cases[k][4]["track"]==t for k in eligible) for t in TRACKS]==[120,0,60],
            "Personal anchors changed")
    jobs = {k:b.fill.sha([LOCK,keys[k]]) for k in sorted(eligible,key=lambda k:b.fill.sha([k,NAME]))}
    print(LOCK,b.fill.sha(sorted(jobs)),len(jobs), flush=True)
    return cases,jobs


def masks(cache, name, key, case, row):
    _,view,records,_,_ = case
    with patch.object(trial,"rule",repair.FORMATS):
        qs, assignments = trial.read(cache, name+"/"+key, view, records)
    require(row["questions"] == (None if qs is None else len(qs)), "Changed planning receipt")
    for a,links in assignments.items():
        require((links is not None) == row["valid"][a] and len(links or {}) == row["added"][a],
                "Changed lookup")
    return {a:rule.allowed(view,links) for a,links in assignments.items()}


def main(args):
    cases, jobs = prepare(args)
    with patch.object(trial,"rule", repair.FORMATS), patch.object(trial,"NAME", NAME):
        run_jobs(args, NAME, jobs, lambda c,k:trial.evaluate(c,k,cases[k],args.assets))
    if not (args.save and (args.live or args.replay)):
        return
    previous = {**load("inquiry")["rows"],**load("inquiry_format")["rows"]}
    cache = local_client(args.out)
    old = {k:masks(cache,trial.NAME,k,cases[k],row) for k,row in previous.items()}
    rows, fresh = {}, {}
    for key,digest in jobs.items():
        receipt = json.loads((args.out/NAME/(key+".json")).read_bytes())
        require(receipt.pop("input") == digest and receipt.pop("policy") == FINGERPRINT, "Stale trial")
        receipt.pop("answers")
        rows[key] = receipt
        fresh[key] = masks(cache, NAME, key, cases[key],receipt)
    b.fill.save(args.save,dict(version=LOCK, rows=rows, old=old, fresh=fresh))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("assets",type=Path)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
