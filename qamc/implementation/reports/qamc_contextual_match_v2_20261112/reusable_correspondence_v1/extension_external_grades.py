"""Grade the first released answers for the two matching disjoint sources."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from pathlib import Path
import fcntl
import json

from extension_trial import (here,repo,read,root,upstream,score,text_request,sampling_key,
                             UsageObservableSampler, SamplingTransportError, RetainedSamplingAttempt,
                             read_reference,sha)
from extension import summarize
from extension_release import coverage


def grades():
    categories, inputs, answers = {}, {}, {}
    summarize(repo,categories,inputs)
    release = coverage(repo,answers)
    assert len(answers)==10 and len({u for u,_ in answers})==2
    _,rubrics,fmt=upstream()
    service=read_reference()[1]
    assert read(root/"pin.json")["service"]==service
    old_root=root.parent/"persist_release_three_judge_v1"
    old={(r["root"],r["model"]):r for r in read(old_root/"private/SETTLED.json")["rows"]
         if not r["draw"] and (r["root"],r["model"]) in answers}
    spec=sha((here/"EXTERNAL_EXTENSION_PROTOCOL.md").read_bytes())
    dest=root.parent/"disjoint_ten_external_grades_v1"
    dest.mkdir(exist_ok=True,mode=0o700)
    def grade(key):
        u,m=key
        cat,p=categories[u],inputs[u]
        w=text_request(rubrics[cat],fmt["build_judge_prompt"](p["memories"],p["query"],answers[key]))
        h=sha(w)
        if key in old:
            row=old[key]
            assert h==row["wire"] and cat==row["category"]
            # This study used the request digest as its allocation's root.
            files=[x for x in (old_root/"Judge/visible").glob("*/record.json") if read(x)["request_sha256"]==h]
            assert len(files)==1
            path=files[0]
            origin="archive"
        else:
            tag="PersistJudge"
            protocol=dict(experiment=dest.name,freeze=spec,model=w["model"],spacing_seconds=3.2,
                          concurrency=1,automatic_retries=0,stages={tag:{k:w[k] for k in ("temperature","max_tokens")}})
            unit=dict(protocol_sha256=sha(protocol),root_id=u,stage=tag,method=m,replicate=1)
            folder=dest/sampling_key(unit)
            path=folder/"visible"/sampling_key(unit)/"record.json"
            if not path.exists():
                sampler=UsageObservableSampler(folder,dict(protocol=protocol,units=[dict(unit=unit,request=w)]))
                try:
                    assert sampler.reference_sha==service
                    try:
                        sampler.perform(unit,w)
                    except (SamplingTransportError,RetainedSamplingAttempt):
                        if not path.exists():
                            raise
                finally:
                    sampler.close()
            origin="new"
        r=read(path)
        assert read(path.with_name("request.json"))==w and r["request_sha256"]==h
        raw=read(path.with_name("response.json"))["answer"] if r["status"]=="OK" else None
        try:
            value=score(cat,raw)["rating"] if raw else None
        except (TypeError,KeyError,ValueError):
            value=None
        if key in old:
            assert old[key]["qwen"]==value
        return value,origin,r["reference_config_sha256"]==service,r
    outcomes=defaultdict(dict)
    costs=Counter()
    with (dest/"runner.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        keys=sorted(answers)
        # Validate all archived matches before dispatching anything.
        results={k:grade(k) for k in keys if k in old}
        fresh=[k for k in keys if k not in old]
        with ThreadPoolExecutor(max_workers=3) as workers:
            results.update(zip(fresh,workers.map(grade,fresh)))
    for (u,m),(value,origin,same,r) in results.items():
        outcomes[categories[u]][m]=value
        costs[origin]+=1
        costs["matched_candidate_service"]+=same
        if origin=="new":
            costs[r["status"]]+=1
            costs["reported_tokens"]+=(r.get("usage") or {}).get("total_tokens",0)
            costs["unknown_usage"]+=not bool(r.get("usage"))
    return dict(coverage=release["matched"],qwen_first_draw_rating=outcomes,cost=costs)

if __name__=="__main__":
    print(json.dumps(grades(),indent=2,sort_keys=True))
