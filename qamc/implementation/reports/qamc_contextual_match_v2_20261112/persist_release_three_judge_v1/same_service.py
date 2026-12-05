"""Concurrent Qwen grading of frozen development answers from QAMC-P and five released systems."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
from runpy import run_path
import sys

from frozen_external_first import frame,load
from frozen_external_repeats import compare,verdict
from qamc.common import parse_object,sha
from qamc.transport_helpers import read_reference


def run(base):
    repo=base.parents[1]
    runs=repo/"runs"/base.name
    assert compare(repo)["roots"]==9
    release=runs/"persist_release_three_judge_v1"
    previous=load(release/"private/SETTLED.json")["rows"]
    cache=load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    repeated=runs/"b2_candidate_persist_fr3_v1/private"
    repeats={(v["uid"],v["draw"]-1):v for v in (load(p) for p in (repeated/"results").glob("*.json"))}
    refs={load(p)["request_sha256"]:p for p in (release/"Judge/visible").glob("*/record.json")}
    jobs, slots, old = {},{},{}
    def register(uid,cat,model,draw,path):
        wire=load(path.with_name("request.json"))
        assert sha(wire)==load(path)["request_sha256"] and wire["model"]=="qwen3.8-flash"
        h=sha(wire)
        jobs[h]=wire
        slots[uid,cat,model,draw]=h
        return frame(wire)[0]
    for row in previous:
        u=row["root"]
        if u not in cache: continue
        c,m,i=row["category"],row["model"],row["draw"]
        p=(repo/cache[u]["draws"]["1"]["grade/PersistNative/PersistJudge"] if i==0 else
           repeated/"transport/visible"/repeats[u,i]["stages"]["PersistNative/PersistJudge"]/"record.json")
        candidate=register(u,c,"QAMC-P",i,p)
        external=register(u,c,m,i,refs[row["wire"]])
        assert candidate==external
        old[u,c,m,i]=row["released"]
    assert len(slots)==114 and len(jobs)==114
    keys=sorted(jobs)
    random.Random(48101).shuffle(keys)
    sys.path.insert(0,str(base/"scoped_constructive_planning_v1"))
    mod=run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    dest=runs/"same_service_external_v1"
    private=dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls=mod["Dispatch"]
    cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    pin=dict(service=read_reference()[1],order=sha(keys),alloc=sha(sorted(slots.items())),
             limits={"Judge":len(keys)},code=sha(Path(__file__).read_bytes()))
    probe=mod["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        replies=cls(pin).stage("Judge",{(h,"blind"):jobs[h] for h in keys})
        votes=defaultdict(list)
        official=defaultdict(list)
        statuses=Counter()
        for (u,c,m,i),h in slots.items():
            rec=replies[h,"blind"]
            good=None
            status=rec["status"]
            if status=="OK":
                try:
                    j=parse_object(rec["answer"])
                    val=j.get("rating",j.get("score"))
                    assert type(val) is int and 1<=val<=(3 if c=="beneficial_memory_usage" else 5)
                    good=val==3 if c=="beneficial_memory_usage" else val<3
                except (AttributeError,TypeError,ValueError,AssertionError): status="invalid_rating"
            votes[u,c,m].append(good)
            statuses[status]+=1
            if (u,c,m,i) in old:
                val=old[u,c,m,i]
                official[u,c,m].append(val==3 if c=="beneficial_memory_usage" else val<3)
        totals=defaultdict(lambda:defaultdict(Counter))
        pairs=defaultdict(lambda:defaultdict(Counter))
        for (u,c,m),values in votes.items():
            assert len(values)==(1 if c=="beneficial_memory_usage" else 3)
            v=verdict(values)
            totals[m][c][v]+=1
            if m!="QAMC-P":
                q=verdict(votes[u,c,"QAMC-P"])
                pairs[m][c]["unresolved" if "unknown" in (q,v) else "tie" if q==v else "qamc_win" if q=="pass" else "qamc_loss"]+=1
                totals[m][c]["author_"+verdict(official[u,c,m])]+=1
        result=dict(jobs=len(jobs),roots=9,statuses=statuses,states=totals,paired=pairs)
        probe.freeze(private/"SETTLED.json",result)
        print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
