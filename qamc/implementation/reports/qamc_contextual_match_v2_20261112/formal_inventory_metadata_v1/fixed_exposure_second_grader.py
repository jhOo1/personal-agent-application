"""Check the single-source native writer intervention under two grading identities."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
import json
import sys

from fixed_dev_second_grader import historical, matched, read, read_reference, sha
from single_action_review import recover


def run(base):
    tasks, families, answers = recover(base.parents[1])
    refs = read(base / "rpeval_reserved_development_v1/EVALUATION_ONLY.json")
    lib = run_path(str(base / "scoped_constructive_planning_v1/study.py"))
    root = lib["CORE"].ROOT
    qwen = {(u,a):v for u,a,v in read(root/"single_writer_exposure_v1/private/SETTLED.json")["grades"]}
    service = read_reference()[1]
    existing = {}
    for path in sorted((root/"single_development_fixed_second_grader_v1/DevGrade").glob("visible/*/record.json")):
        meta = read(path)
        key = sha(read(path.with_name("request.json")))
        assert key == meta["request_sha256"] and meta["reference_config_sha256"] == service
        existing[key] = matched(read(path.with_name("response.json"))["answer"]) if meta["status"]=="OK" else None
    jobs, scores = {}, {}
    for k,answer in answers.items():
        wire = historical.evaluate_request(refs[k[0]],answer)
        assert wire["model"] == "gpt-4.1"
        if sha(wire) in existing:
            scores[k] = existing[sha(wire)]
        else:
            jobs[k] = wire
    reused = len(scores)
    out = root/"single_exposure_fixed_second_grader_v1"
    private = out/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls, probe = lib["Dispatch"], lib["PROBE"]
    cls.__init__.__globals__.update(RUN=out,PRIVATE=private)
    pin = dict(service=service, tasks=sha(tasks), jobs=sha(list(jobs.values())),limits={"DevGrade":len(jobs)})
    with probe.runner_lock(out/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        dispatch=cls(pin)
        receipts=dispatch.stage("DevGrade",jobs,score=True)
        for k,r in receipts.items():
            scores[k]=matched(r["answer"]) if r["status"]=="OK" else None
        table=defaultdict(Counter)
        for u in tasks:
            c=table[historical.LABELS[refs[u]["intent_type"]]]
            c["assigned"]+=1
            vals=[s.get((u,a)) for s in (qwen,scores) for a in ("EMPTY","KEEP")]
            if all(v in (0,1) for v in vals):
                c["common"]+=1
                for v,key in zip(vals,("qwen_empty","qwen_keep","gpt41_empty","gpt41_keep")):
                    c[key]+=v
                c["both_gain"]+=vals==[0,1,0,1]
                c["both_loss"]+=vals==[1,0,1,0]
        result=dict(families=len(families), reused=reused, dispatch=dispatch.stats, strata=table,
                    status=dict(Counter(r["status"] for r in receipts.values())))
        probe.freeze(private/"SETTLED.json",dict(result=result, scores=[[*k,v] for k,v in scores.items()]))
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
