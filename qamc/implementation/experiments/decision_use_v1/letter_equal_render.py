"""Apply identical emphasis permissions to Des2Gen's own Apply decisions.
This control never changes an answer except to add Markdown delimiters.
Use the original assessor on changed text only. No labels enter rendering.
"""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import sys

from ds_writer_inputs import configure
from letter_follow_run import RECOVERY
from study.replay_letters import interval

NAME = "letter-equal-emphasis-1"


def prepare(root):
    sys.path.insert(0,str(RECOVERY))
    import drafts
    run, review = drafts.runner(root)
    rows, roster, _ = drafts.verify(run,review,root)
    layers, assigned, _ = drafts.partitions(run,review,root,rows,roster)
    readers = {d:drafts.actor_reader(run,review,d) for d in layers}
    cases, totals = {}, {}
    controls = Counter()
    engine = run.entry_render.complete.__globals__['_RENDER']
    ids = json.loads(Path(__file__).with_name("letter_panel.json").read_bytes())["rows"]
    for item in ids:
        i,k = item["i"],item["draw"]-1
        job = (i,"DES2GEN",k)
        key = run.job_id(job)
        actor = readers[assigned[key]]
        scores,(_,wire,answer),delivery = actor.trial(job,rows,roster)
        assert answer == delivery
        body = json.loads(wire["messages"][-1]["content"])
        _,task,sources,_ = run.public(rows[i]["prompt"])
        assert body["source_evidence"] == sources
        decisions = body["applicability_decisions"]
        assert [r["memory_id"] for r in decisions] == [s["memory_id"] for s in sources]
        assert all(r["decision"] in ("Apply","Suppress") for r in decisions)
        chosen = [s for s,r in zip(sources,decisions,strict=True) if r["decision"] == "Apply"]
        # complete() uses exact lines as its permission interface.
        view = dict(messages=[dict(role="user",content="\n".join(s["text"] for s in chosen))])
        after = run.entry_render.complete(task,sources,view,answer)
        def permits(s):
            return engine["EMPHASIS"].search(s["text"]) and not engine["NEGATED"].search(s["text"])
        if any(map(permits,sources)):
            controls["with_emphasis"] += 1
        if any(map(permits,chosen)):
            controls["apply"] += 1
            if "**" in answer or "__" in answer or "<strong" in answer.lower():
                controls["marked"] += 1
        # Validate the same interface on every direct writer, including unchanged text.
        if roster[i]["route"] == "compiled":
            checkjob = (i,"QAMC",k)
            reader = readers[assigned[run.job_id(checkjob)]]
            _,(_,actual,raw),sent = reader.trial(checkjob,rows,roster)
            shown = actual["messages"][0]["content"].splitlines()
            same = "\n".join(s["text"] for s in sources if s["text"] in shown)
            proxy = dict(messages=[dict(role="user",content=same)])
            assert run.entry_render.complete(task,sources,proxy,raw) == sent
            controls["direct"] += 1
            controls["edits"] += int(raw != sent)
        assert key not in totals
        totals[key] = [item["task"],scores["joint"],item["final"][0]]
        if after != answer:
            cases[key] = (job,after,answer,scores)
    assert len(totals)==1170 and sum(r[1] for r in totals.values())==521
    assert sum(r[2] for r in totals.values())==676
    print("Unchanged",1170-len(cases),"changed",len(cases),flush=True)
    print(controls,flush=True)
    assert controls["direct"] == 468 and controls["edits"] == 40
    return run, drafts, rows, cases, totals, controls


def main():
    parser = ArgumentParser()
    parser.add_argument("private",type=Path)
    m = parser.add_mutually_exclusive_group()
    m.add_argument("--live",action="store_true")
    m.add_argument("--replay",action="store_true")
    opts=parser.parse_args()
    args=configure(opts.private.resolve())
    args.live,args.replay,args.expected_slots=opts.live,opts.replay,5
    run,drafts,rows,cases,totals,controls=prepare(opts.private.resolve()/"benchpres-full-qwen")
    sys.modules.pop("run",None)
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import note_run
    import paired_jobs as jobs
    assert run.fill.ACTIVE == jobs.b.fill.ACTIVE == "qwen3.8-flash-next"
    class Dispatch(note_run.Dispatch):
        def __init__(self, folder, *, rpm, per_key):
            super().__init__(folder,rpm=20,per_key=12,fifth_api_key=None)
            assert len(self.request_counts)==5 and self.ceiling<=12
        def load_stage(self,name,workers):
            super().load_stage(name,60)
            print("5 slots, 12 per key, 20 RPM, 60 workers",flush=True)
            return 60
    def score(client,k):
        out = drafts.grade(run,rows,k,cases[k],client)
        return dict(result=out["scores"],grade_calls=out["trace"])
    stamps={k:run.fill.sha([NAME,run.fill.ACTIVE,rows[j[0][0]],j[1]]) for k,j in cases.items()}
    if cases:
        with patch.object(jobs.b,"Dispatch",Dispatch):
            jobs.run_jobs(args,NAME,stamps,score)
    if not args.replay:
        return
    groups={}
    for k,(task,before,ours) in totals.items():
        new=before
        if k in cases:
            result=json.loads((args.out/NAME/(k+".json")).read_bytes())
            assert result["input"]==stamps[k] and result["policy"]==jobs.FINGERPRINT
            new=result["result"]["joint"]
        part=groups.setdefault(task,Counter())
        part.update(n=1,before=before,rendered=new,ours=ours,changed=int(k in cases),
                    gains=int(new>before),losses=int(new<before))
    assert len(groups)==39 and all(x["n"]==30 for x in groups.values())
    data=sum(groups.values(),Counter())
    ci=interval([v["ours"]-v["rendered"] for v in groups.values()],[30]*39)
    print(data,ci)
    out=dict(totals=data,by_request=list(groups.values()),difference=ci,controls=controls)
    Path(__file__).with_suffix(".json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
