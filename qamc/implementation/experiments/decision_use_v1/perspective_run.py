"""Test whether a neutral tone and a neutral account require different edits."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json

import letter_panel as panel
from confirmation_results import require
from paired_jobs import FINGERPRINT, b, options, run_jobs
from qamc import letter_perspective as policy

NAME = "letter-perspective-v1"
ARMS = ("general","local")
LOCK = b.fill.sha([panel.LOCK,*[sha256(Path(f).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                                  for f in (policy.__file__,__file__)]])


def summary(row,text,fields,scores):
    flags = {name:[] for name in ("perspective","presentation","other")}
    tone = None
    for j,attr in enumerate(row["preference_attribute"]):
        cat = ("perspective" if policy.PERSPECTIVE.search(attr) else
               "presentation" if policy.PRESENTATION.search(attr) else "other")
        flags[cat].append(int(fields[f"BenchAttr{j}"]["follow"]))
        if "neutral tone" in attr.lower():
            tone = flags[cat][-1]
    require(len(flags["perspective"])==1, "Missing stance")
    return dict(grades=panel.encode(scores), perspective=flags["perspective"][0],
                presentation=sum(flags["presentation"]),other=sum(flags["other"]),length=len(text.split()),
                tone=tone)


def prepare(root,full,stage):
    rows, roster = full.dataset(root)
    question = sorted({r["question"] for r in roster})
    profiles = sorted({r["profile"] for r in roster})
    pilot = {r[3]["question"] for r in panel.lp.panel(full,root).values()}
    histories, trials = {}, {}
    for i,(row,m) in enumerate(zip(rows,roster,strict=True)):
        _, task, records, _ = full.public(row["prompt"])
        if not policy.directions(records):
            continue
        for draw in (1,2,3):
            label = f"{i:03d}-QAMC-{draw}"
            text,old = panel.original(root,label,m,draw)
            histories[label] = dict(i=i,draw=draw,profile=profiles.index(m["profile"]),
                                    assignment=question.index(m["question"]),
                                    original=summary(row,text,old["fields"],old["scores"]))
            if draw != 1 or (m["question"] in pilot)!=(stage=="pilot"):
                continue
            specs = {a:policy.request(task,text,records,a,b.fill.SOURCE) for a in ARMS}
            require(specs["general"]["messages"][1]==specs["local"]["messages"][1], "Payload mismatch")
            for a,spec in specs.items():
                trials[a+"_"+label] = (row,spec)
    jobs = {key:b.fill.sha([LOCK,key,trials[key]]) for key in
            sorted(trials,key=lambda l:b.fill.sha([NAME,l]))}
    require(len(histories)==234 and len(jobs)==(32 if stage=="pilot" else 124), "Panel drift")
    return histories,jobs,trials


def main(args):
    root = args.root.resolve()
    full = panel.lp.benchmark(root)
    history,jobs,trials = prepare(root,full,args.panel)
    name = NAME+"-"+args.panel
    print(LOCK, b.fill.sha(history), len(jobs), flush=True)
    if args.history is not None:
        b.fill.save(args.history,history)

    def evaluate(client,key):
        row,spec = trials[key]
        answer = panel.joint.editor(client,name+"/"+key,spec)
        fields,scores = panel.lp.judge(full,row,answer,client)
        require(len(fields)==6, "Incomplete grade")
        return dict(answer=b.fill.sha(answer),result=summary(row,answer,fields,scores))

    run_jobs(args,name,jobs,evaluate)
    if args.live or args.replay:
        rows = {}
        for key,digest in jobs.items():
            r = json.loads((args.out/name/(key+".json")).read_bytes())
            require(r["input"]==digest and r["policy"]==FINGERPRINT,"Stale input")
            arm,label = key.split("_")
            rows.setdefault(label,{})[arm] = r["result"]
        if args.save:
            b.fill.save(args.save,dict(version=LOCK,panel=args.panel,rows=rows))


if __name__ == "__main__":
    p = options(ArgumentParser(description=__doc__))
    p.add_argument("--panel",choices=("pilot","extension"),required=True)
    p.add_argument("--save",type=Path)
    p.add_argument("--history",type=Path)
    main(p.parse_args())
