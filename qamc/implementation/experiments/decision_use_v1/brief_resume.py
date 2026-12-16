"""Restore verbatim apostrophes in exhausted planner receipts before any grading."""
from argparse import ArgumentParser
import json
from pathlib import Path
from unittest.mock import patch
import brief_run as run
from paired_jobs import base, local_client, b, wire, options, FINGERPRINT, validated
from confirmation_results import require


def restore(task, raw):
    text = task["query"]
    items = base.array(raw)
    for value in items:
        anchor = value["anchor"]
        if anchor not in text:
            # Restore only an ASCII apostrophe that the source prints as U+2019.
            flat = text.replace("\u2019","'")
            require(anchor.count("'") > 0 and flat.count(anchor)==1, "Nonunique or unrelated edit")
            start = flat.index(anchor)
            value["anchor"] = text[start:start+len(anchor)]
    return base.plan(task,json.dumps(items))


def recover(args):
    scenes = run.prepare(args)
    folder = args.out/(run.NAME+"-plan")
    manifest = json.loads((folder/"manifest.json").read_bytes())
    cache = local_client(args.out)
    require(cache.api is None, "Only recorded plans allowed")
    for part in run.rule.PARTS:
        k = "11-"+part
        task = run.rule.assignment(scenes["11"],part)
        sig = b.fill.sha([run.WRITER, run.LOCK, k,task])
        require(manifest["jobs"][k]==sig and manifest["policy"]==FINGERPRINT, "Changed plan")
        req = wire(base.PLAN,task,4096)
        slot = run.NAME+"/plan/"+k
        try:
            validated(cache,slot,"Plan",req,lambda raw:base.plan(task,raw))
        except ValueError:
            pass
        else:
            raise ValueError("Strict success cannot be replaced")
        raw = cache.ask(slot+"/0","Plan",req)
        row = dict(input=sig,policy=FINGERPRINT,decisions=restore(task,raw))
        path = folder/(k+".json")
        if path.exists():
            require(json.loads(path.read_bytes())==row,"Mismatched recovery")
        else:
            require(args.live,"Recovery missing")
            b.fill.save(path,row)
        print(k,"Restored matching punctuation in first receipt",flush=True)


if __name__ == "__main__":
    parser = options(ArgumentParser(description=__doc__))
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    recover(args)
    if args.replay:
        original = run.validated
        def replay(client,slot,stage,req,parse):
            if slot in {run.NAME+"/plan/11-"+p for p in run.rule.PARTS}:
                task=json.loads(req["messages"][1]["content"])
                return restore(task,client.ask(slot+"/0",stage,req))
            return original(client,slot,stage,req,parse)
        with patch.object(run,"validated",replay):
            run.main(args)
    else:
        run.main(args)
