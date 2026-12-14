"""Recipient-side preservation and matched length control on first-round messages."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json

import focus_run as prior
from confirmation_results import require
from paired_jobs import run_jobs, options, FINGERPRINT, b
from qamc import recipient_edit as policy

NAME = "recipient-edit-v1"
LOCK = b.fill.sha([prior.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                 for f in (policy.__file__,__file__)]])
ARMS = ("trim","keep")


def prepare(args,full):
    _, full_cases = prior.prepare(args,full)
    index = {}
    for label,(row, spec, i, assignment) in full_cases.items():
        if not label.startswith("trim_"):
            continue
        for arm in ARMS:
            key = arm+"_"+label.split("_",1)[1]
            request = policy.request(spec,arm)
            require(request["messages"][1] == spec["messages"][1], "Changed payload")
            index[key] = (row,request,i,assignment)
    jobs = {key:b.fill.sha([LOCK, key, index[key]]) for key in
            sorted(index,key=lambda k:b.fill.sha([NAME,k]))}
    require(len(jobs) == (32 if args.panel=="pilot" else 124),"Misaligned panel")
    return jobs,index


def main(args):
    full = prior.panel.lp.benchmark(args.root.resolve())
    jobs, index = prepare(args,full)
    name = NAME + "-" + args.panel
    print(LOCK, len(jobs), args.panel, flush=True)

    def trial(client,label):
        row,spec,i,assignment = index[label]
        answer = prior.panel.joint.editor(client,name+"/"+label,spec)
        fields,metrics = prior.panel.lp.judge(full,row,answer,client)
        require(len(fields)==6,"Incomplete grades")
        stats = prior.panel.joint.summary(answer,fields,metrics,row["preference_attribute"])
        return dict(i=i,assignment=assignment,ratings=stats,answer=b.fill.sha(answer))

    run_jobs(args,name,jobs,trial)
    if args.live or args.replay:
        rows = {}
        for key,digest in jobs.items():
            item = json.loads((args.out/name/(key+".json")).read_bytes())
            require(item["input"] == digest and item["policy"] == FINGERPRINT, "Stale input")
            arm = key.split("_")[0]
            row = rows.setdefault(item["i"],dict(i=item["i"],assignment=item["assignment"]))
            require(row["assignment"] == item["assignment"] and arm not in row,"Wrong pairing")
            row[arm] = item["ratings"]
        if args.save:
            b.fill.save(args.save,dict(version=LOCK,panel=args.panel,rows=[rows[k] for k in sorted(rows)]))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--panel",choices=("pilot","extension"),required=True)
    p.add_argument("--save",type=Path)
    main(p.parse_args())
