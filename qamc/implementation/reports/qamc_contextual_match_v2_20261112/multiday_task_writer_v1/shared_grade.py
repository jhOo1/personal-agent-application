"""Restore cross-root generation sharing using the first preregistered root per wire."""
from pathlib import Path
from runpy import run_path
from collections import Counter
import sys
import json
from trial import read, CORE, CROSS, RANK, sha, DURATION

def settle(repo):
    base=Path("reports/qamc_contextual_match_v2_20261112")
    root=repo/"runs"/base.name
    old=root/"multiday_task_writer_v1"
    dest=root/"multiday_task_writer_shared_grades_v1"
    pin=read(old/"private/FROZEN.json")
    cards=read(root/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
    requests=pin["requests"]
    representative={}
    for u,a,h in sorted(requests):
        representative.setdefault(h,(u,a))
    assert len(representative)==6
    source={}
    for p in (old/"Writer/visible").glob("*/record.json"):
        rec=read(p)
        h=rec["request_sha256"]
        if representative[h]==(rec["unit"]["root_id"],rec["unit"]["method"]):
            assert sha(read(p.with_name("request.json")))==h
            source[h]=read(p.with_name("response.json"))["answer"] if rec["status"]=="OK" else None
    assert set(source)==set(representative)
    tracks=("DetailedJudge","Figure14Judge")
    private=dest/"private"
    private.mkdir(parents=True,mode=0o700,exist_ok=True)
    spec=dict(service=pin["service"],representatives=sorted([h,*k] for h,k in representative.items()),limits={t:len(requests) for t in tracks})
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",spec)
        if (private/"SETTLED.json").exists():return read(private/"SETTLED.json")
        cls=run_path(str(repo/base/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(spec)
        rows={}
        for t in tracks:
            jobs={(u,a):dict(CORE.judge_wire_for(cards[u]["score_frames"][t],source[h]),model="qwen3.8-flash") for u,a,h in requests if source[h]}
            results=dispatch.stage(t,jobs,score=True)
            for u,a,h in requests:
                c=cards[u]
                entry=rows.setdefault(u,dict(task=sha(c["task"])[:12],positions=c["positions"],stratum=c["stratum"],score={}))
                g=CROSS["score"](results.get((u,a),{"status":"MISSING"}),c["positions"],t)
                entry["score"].setdefault(t,{})[a]=g.get("match",g).get("matched") if g["status"]=="OK" else None
        records=[read(p) for p in dest.glob("*/visible/*/record.json")]
        out=dict(rows=list(rows.values()),dispatch=dispatch.stats,statuses=dict(Counter(r["status"] for r in records)),tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),unknown_usage=sum(not r.get("usage") for r in records))
        probe.freeze(private/"SETTLED.json",out)
        return out

if __name__=="__main__":
    print(json.dumps(settle(Path(sys.argv[1]).resolve()),indent=2))
