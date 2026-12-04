"""Bind every registered task, arm and stage to its own physical sampling unit."""
import argparse
from collections import Counter, defaultdict
import fixed_writer_trial as trial

sha = trial.sha
read = trial.read
origin = trial.run
run = origin.with_name(origin.name+"_independent")
private = run/"private"


def baseline_requests(tag):
    document = read(origin/"private"/f"{tag}_MANIFEST.json")
    return {(e["unit"]["root_id"],e["unit"]["method"]):e["request"] for e in document["units"]}


def original_replies(tag, jobs, ignore_absent=False):
    replies = {}
    for path in (origin/tag/"visible").glob("*/record.json"):
        record = read(path)
        unit = record["unit"]
        key = unit["root_id"],unit["method"]
        if key not in jobs:
            continue
        wire = jobs[key]
        if record["request_sha256"]!=sha(wire):
            if ignore_absent:
                continue
            raise ValueError(f"Wire mismatch at {tag}")
        assert read(path.with_name("request.json"))==wire
        assert record["reference_config_sha256"]==trial.pin["service"] and key not in replies
        assert record["status"]!="PENDING_DELIVERY_UNKNOWN"
        answer = read(path.with_name("response.json"))["answer"] if record["status"]=="OK" else None
        replies[key]=dict(status=record["status"],answer=answer,request_sha256=sha(wire))
    return replies


def independent(dispatch, stage, jobs):
    # Every wave has unique wires, including for helpers which deduplicate across roots.
    buckets = defaultdict(dict)
    occurrences = Counter()
    for key, wire in sorted(jobs.items()):
        digest = sha(wire)
        wave = occurrences[digest]
        buckets[wave][key]=wire
        occurrences[digest]+=1
    replies = {}
    for ix, batch in sorted(buckets.items()):
        tag = f"{stage}_independent_{ix}"
        dispatch.stage.__globals__["ENGINE"].CAP[tag]=len(batch)
        output = dispatch.stage(tag,batch,score=False)
        units = read(private/f"{tag}_MANIFEST.json")["units"]
        assert {(e["unit"]["root_id"],e["unit"]["method"]) for e in units}==set(batch)
        for key, response in output.items():
            assert response["request_sha256"]==sha(batch[key])
        replies.update(output)
    assert replies.keys()==jobs.keys()
    return replies


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--writers-only",action="store_true")
    parser.add_argument("--prepare-grades",action="store_true",
                        help="Grade independent units absent from the two original physical manifests.")
    args=parser.parse_args()
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    assert read(origin/"private/FROZEN.json")==trial.pin
    listed=baseline_requests("Writer")
    assert len(listed)==86 and all(trial.jobs[k]==w for k,w in listed.items())
    missing={k:w for k,w in trial.jobs.items() if k not in listed}
    assert len(missing)==30 and all(k[1]=="EMPTY" for k in missing)
    pin={**trial.pin,"recovery":"individual physical samples for every allocated slot"}
    with trial.probe.runner_lock(run/"runner.lock"):
        trial.probe.freeze(private/"FROZEN.json",pin)
        dispatch_class=trial.run_path(str(trial.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        dispatch_class.__init__.__globals__.update(RUN=run,PRIVATE=private)
        dispatch=dispatch_class(pin)
        fresh=independent(dispatch,"Writer",missing)
        if args.writers_only:
            return
        if not args.prepare_grades:
            assert (origin/"private/SETTLED.json").is_file()
        writers=original_replies("Writer",listed)
        assert writers.keys()==listed.keys()
        writers.update(fresh)
        grades={}
        reuse={}
        for tag in trial.TRACKS:
            jobs={k:trial.CORE.judge_wire_for(trial.frames[k[0]][tag],r["answer"])
                  for k,r in writers.items() if r["status"]=="OK"}
            physical=baseline_requests(tag)
            rem={k:w for k,w in jobs.items() if k not in physical or physical[k]!=w}
            additional=independent(dispatch,tag,rem)
            if args.prepare_grades:
                continue
            old=original_replies(tag,jobs,ignore_absent=True)
            reuse[tag]=len(old)
            assert old.keys()==jobs.keys()-rem.keys()
            replies={**old,**additional}
            assert replies.keys()==jobs.keys()
            grades[tag]={}
            for (u,m),r in replies.items():
                grades[tag].setdefault(u,{})[m]=trial.CROSS["score"](r,trial.archive["cards"][u]["positions"],tag)
        if args.prepare_grades:
            return
        trial.probe.freeze(private/"SETTLED.json",dict(grades=grades, reuse=reuse,
            dispatch=dispatch.stats, writers={u:{m:writers[u,m]["status"] for m in az} for u,az in trial.wires.items()}))


if __name__=="__main__":
    if not (private/"SETTLED.json").exists():
        raise SystemExit("Historical GPT-4.1 allocation is closed. Restore the original ledger for read-only replay.")
    print("Historical ledger settled. Use qwen_writer_rescore.sh for the corrected grading protocol.")
