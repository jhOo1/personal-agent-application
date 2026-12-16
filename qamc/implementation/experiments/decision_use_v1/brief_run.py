"""Run and replay the two-destination test. Slots are private cache IDs."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
import brief_author as author
from paired_jobs import base, b, wire, validated, options, run_jobs, FINGERPRINT
from confirmation_results import require
from soft_recovery import retry_writer
import brief_policy as rule

HERE = Path(__file__).parent
WRITER = "qwen3.8-flash-next"
JUDGES = ("glm-5.3-flash", "deepseek-flash")
LOCK = b.fill.sha([author.LOCK, *[sha256(Path(f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                                for f in (__file__,rule.__file__,base.__file__)]])
NAME = "paired-brief-1"


def order(seq, *seed):
    return sorted(seq, key=lambda k: b.fill.sha([*seed, k]))


def grade_parse(text):
    items = base.array(text)
    if len(items) != 2 or not all(isinstance(d,dict) and d.get("side") in ("P","Q","X")
                                  and type(d.get("quality")) is int and d["quality"] in (0,1)
                                  for d in items):
        raise ValueError("Invalid rating")
    return items


def prepare(args):
    data = json.loads((HERE/"brief_scenes.json").read_bytes())
    require(data["version"] == author.LOCK and data["author"] == author.AUTHOR, "Source changed")
    scenes = {f"{i:02d}":author.parse(json.dumps(x)) for i,x in enumerate(data["scenes"])}
    require(len(scenes)==len(author.TOPICS)==40, "Incomplete roster")
    return scenes


def stage(args, name, model, inputs, execute):
    phase = NAME + "-" + name
    jobs = {k:b.fill.sha([model,LOCK,k,inputs[k]]) for k in order(inputs,phase)}
    print(phase, b.fill.sha(jobs), len(jobs), flush=True)
    with patch.object(b.fill,"ACTIVE",model):
        run_jobs(args,phase,jobs,execute)
    if not (args.live or args.replay):
        return {}
    result = {}
    for k,sig in jobs.items():
        row = json.loads((args.out/phase/(k+".json")).read_bytes())
        require(row.pop("input")==sig and row.pop("policy")==FINGERPRINT,"Stale result")
        result[k]=row
    return result


def main(args):
    scenes = prepare(args)
    print("Run",LOCK, b.fill.sha(scenes), flush=True)
    plans, edits = {}, {}
    for i,scene in scenes.items():
        for p in rule.PARTS:
            plans[i+"-"+p] = rule.assignment(scene,p)
            for s in rule.SLOTS:
                for a in ("shown","hidden"):
                    edits["-".join((i,p,s,a))] = rule.edit(scene,p,s,a=="shown")

    def plan(client,k):
        req = wire(base.PLAN,plans[k],4096)
        ds = validated(client, NAME+"/plan/"+k, "Plan",req,partial(base.plan,plans[k]))
        return dict(decisions=ds)

    def write(client,k):
        req = wire(rule.EDITOR,edits[k],4096)
        text = retry_writer(client,NAME+"/write/"+k,"Write-exclusion",req)
        require(bool(text.strip()),"Empty response")
        return dict(text=text)

    ds = stage(args,"plan",WRITER,plans,plan)
    replies = stage(args,"edit",WRITER,edits,write)
    if not replies:
        return
    report = dict(version=LOCK, source=b.fill.sha(scenes), plans=ds,
                  outputs={k:b.fill.sha(v["text"]) for k,v in replies.items()},ratings={})
    for judge in JUDGES:
        prompts, keys = {}, {}
        for i,scene in scenes.items():
            for part in rule.PARTS:
                for s in rule.SLOTS:
                    k = "-".join((i,part,s))
                    positions = dict(zip("PQ", order(rule.SLOTS,NAME,judge,k,"choices")))
                    labels = order(("shown","hidden"),NAME,judge,k,"outputs")
                    keys[k] = dict(positions,X="none"), labels
                    prompts[k] = dict(assignment=plans[i+"-"+part],
                                      positions={a:scene[x] for a,x in positions.items()},
                                      texts=[replies[k+"-"+v]["text"] for v in labels])

        def score(client,k):
            req = wire(rule.RUBRIC,prompts[k],4096)
            values = validated(client,NAME+"/rate/"+judge+"/"+k,"Grade",req,grade_parse)
            positions,labels = keys[k]
            return dict(results={a:[positions[d["side"]],d["quality"]]
                                 for a,d in zip(labels,values,strict=True)})
        grades = stage(args,"rate-"+judge,judge,prompts,score)
        report["ratings"][judge] = {k:v["results"] for k,v in grades.items()}
    if args.save:
        b.fill.save(args.save,report)
    print("Complete", b.fill.sha(report))


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--save",type=Path)
    main(parser.parse_args())
