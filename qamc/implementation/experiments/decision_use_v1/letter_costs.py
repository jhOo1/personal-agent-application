"""Reconstruct per-method letter generation cost, with retries and brevity edits.

Logical call counts include all returned generations, even for invalid selectors
or repeated prompts. Served tokens are from the receipts. No grading or API calls.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

from ds_writer_inputs import configure
from letter_follow_run import RECOVERY, read

ROOT = Path(__file__).resolve().parent


def report(private):
    args = configure(private)
    sys.path.insert(0,str(RECOVERY))
    import drafts
    root = private/"benchpres-full-qwen"
    run,review = drafts.runner(root)
    rows,roster,_ = drafts.verify(run,review,root)
    layers,assigned,_ = drafts.partitions(run,review,root,rows,roster)
    expected = {run.job_id(j):j for j in run.ordering(roster)}
    counts = {name:Counter() for name in ("QAMC","DES2GEN","SELECTIVITY")}

    def tally(method,folder,key,slot,stage,answer=None):
        for retry in range(4):
            rec = read(folder/f"{key}-{retry}.json")
            if rec.get("answer"):
                assert rec["stage"]==stage and rec["slot"]==slot and rec["model"]==run.fill.ACTIVE
                if answer and run.fill.sha(rec["answer"])!=answer:
                    assert method=="QAMC" and stage=="Actor"
                    assert item["answer"].replace("**","")==rec["answer"]
                    counts[method]["format"] += 1
                usage = rec["usage"]
                n = counts[method]
                n["calls"] += 1
                n[stage] += 1
                if usage:
                    n["tokens"] += usage["total_tokens"]
                    n["receipts"] += 1
                return
        raise AssertionError("Missing generation")

    class FailedSelector(review.Replay):
        def ask(self, slot, stage, wire):
            text = super().ask(slot,stage,wire)
            assert stage=="Selector"
            tally(self.method,self.directory,self.key,slot,stage,run.fill.sha(text))
            counts[self.method]["failed_panel_calls"] += 1
            return text

    for layer in layers:
        observer = FailedSelector(run,layer)
        for f in (layer/"issues").glob("*.json"):
            job = expected[f.stem]
            observer.method = job[1]
            observer.job(job,rows,roster,True)
    for label,layer in assigned.items():
        item = read(layer/"answers"/(label+".json"))
        method = item["method"]
        assert expected[label][1]==method
        counts[method]["n"] += 1
        for stage,slot,stamp in item["trace"]:
            assert stage in ("Selector","Actor")
            tally(method,layer/"calls",stamp,slot,stage,item["answer_sha256"] if stage=="Actor" else None)
    sys.modules.pop("run",None)
    sys.path.insert(0,str(ROOT))
    import letter_panel as lp
    cache = lp.local_client(args.out)
    assert cache.api is None

    class Editor:
        def ask(self,slot,stage,wire):
            output = cache.ask(slot,stage,wire)
            params = {k:v for k,v in wire.items() if k not in ("stream","stream_options")}
            params["model"] = run.fill.ACTIVE
            key = run.fill.sha([slot,params])
            tally("QAMC",cache.cache,key,slot,"Actor",run.fill.sha(output))
            counts["QAMC"]["brevity"] += 1
            return output

    for e in read(ROOT/"letter_panel.json")["rows"]:
        if e["origin"]=="unchanged":
            continue
        i,k=e["i"],e["draw"]
        row = rows[i]
        name = f"{i:03d}-QAMC-{k}"
        raw,_ = lp.original(root,name,roster[i],k)
        _,task,sources,_ = run.public(row["prompt"])
        spec = lp.joint.joint_request(run,row,lp.lp.editor_wire(task["query"],raw,lp.lp.author_cues(sources),"brief"))
        if k>1:
            slot = lp.NAME+"/"+name
            path = args.out/lp.NAME/(name+".json")
        elif e["origin"]=="pilot":
            slot = name
            path = args.out/lp.joint.NAME/(name+".json")
        else:
            slot = lp.extension.NAME+"/together_"+name
            path = args.out/lp.extension.NAME/("together_"+name+".json")
        assert run.fill.sha(lp.joint.editor(Editor(),slot,spec))==read(path)["answer"]
    assert all(x["n"]==x["Actor"]-x["brevity"]==1170 for x in counts.values())
    assert counts["QAMC"]["brevity"]==234 and counts["QAMC"]["format"]==40
    return counts


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("private",type=Path)
    result = report(p.parse_args().private.resolve())
    print(result)
    Path(__file__).with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
