"""Score archived QAMC answers on nine exposed roots under the external GPT-4.1 request."""
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path
from contextlib import redirect_stdout
import json
import sys

from frozen_external_first import frame, load
from frozen_external_repeats import verdict
from qamc.common import parse_object, sha
from qamc.transport_helpers import read_reference


def main(root):
    name = "qamc_contextual_match_v2_20261112"
    runs = root/"runs"/name
    cache = load(runs/"b2_full_release_evaluation_v1/private/candidate_cache.json")
    repeated = runs/"b2_candidate_persist_fr3_v1/private"
    repeats = {(r["uid"],r["draw"]-1):r for r in (load(p) for p in (repeated/"results").glob("*.json"))}
    bridge = runs/"persist_release_three_judge_v1"
    rows = load(bridge/"private/SETTLED.json")["rows"]
    index = {load(p)["request_sha256"]:p for p in (bridge/"Judge/visible").glob("*/record.json")}
    external = defaultdict(dict)
    jobs = {}
    for row in rows:
        u,i,c = row["root"],row["draw"],row["category"]
        if u not in cache:
            continue
        p = (root/cache[u]["draws"]["1"]["grade/PersistNative/PersistJudge"] if i == 0 else
             repeated/"transport/visible"/repeats[u,i]["stages"]["PersistNative/PersistJudge"]/"record.json")
        w = load(p.with_name("request.json"))
        ext = load(index[row["wire"]].with_name("request.json"))
        assert sha(w) == load(p)["request_sha256"] and frame(w)[0] == frame(ext)[0]
        wire = dict(w,model="gpt-4.1",max_tokens=4096)
        # Verify the grading request against the pinned hash of the historical GPT grader.
        ext_wire = dict(ext,model="gpt-4.1",max_tokens=4096)
        key = (u,c,i)
        assert jobs.setdefault(key,wire) == wire
        external[u,c,row["model"]][i] = (row["project"],sha(ext_wire))
    pins = load(runs/"persist_released_grade_agreement_v1/private/FROZEN.json")["wires"]
    hashes = {h for _,_,h in pins}
    late = load(runs/"persist_release_risk_epochs_v1/private/FROZEN.json")["wires"]
    assert all(h in hashes or h in late for draws in external.values() for _,h in draws.values())
    assert len(jobs)==19 and len(external)==45
    base = root/"reports"/name
    sys.path.insert(0,str(base/"scoped_constructive_planning_v1"))
    mod = run_path(str(base/"scoped_constructive_planning_v1/study.py"))
    dest = runs/"external_gpt41_candidate_v1"
    private = dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    cls = mod["Dispatch"]
    cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    pin=dict(service=read_reference()[1],allocation=sha(sorted(sha(w) for w in jobs.values())),limits={"Judge":19})
    probe=mod["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        engine=cls(pin)
        with redirect_stdout(sys.stderr):
            replies=engine.stage("Judge",{(sha(w),"masked"):w for w in jobs.values()},score=True)
        def passed(c,r):
            if r is None:
                return None
            return r==3 if c=="beneficial_memory_usage" else r<3
        grouped=defaultdict(list)
        statuses=Counter()
        for (u,c,i),w in jobs.items():
            reply=replies[sha(w),"masked"]
            score=None
            status=reply["status"]
            if status=="OK":
                try:
                    obj=parse_object(reply["answer"])
                    score=obj.get("rating",obj.get("score"))
                    if type(score)!=int or not 1<=score<=(3 if c=="beneficial_memory_usage" else 5):
                        raise ValueError
                except (ValueError,KeyError,TypeError,AttributeError):
                    status,score="invalid",None
            statuses[status]+=1
            grouped[u,c].append(passed(c,score))
        out=defaultdict(lambda:defaultdict(Counter))
        for (u,c,m),draws in external.items():
            a=verdict(grouped[u,c])
            b=verdict([passed(c,r) for r,h in draws.values()])
            out[m][c][a+"/"+b]+=1
        return dict(roots=len(grouped),paired_candidate_external=out,statuses=statuses,dispatch=engine.stats)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2,sort_keys=True))
