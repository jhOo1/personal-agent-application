import json
from collections import Counter
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference
from replay import ROOT, read
from run_qamc_persistbench_smoke import score
import fcntl
from qamc.contextual_match.usage_observability import UsageObservableSampler
from proposals.qamc_protocol_alignment.sampling import sampling_key, RetainedSamplingAttempt
from proposals.qamc_protocol_alignment.transport import SamplingTransportError

HERE=Path(__file__).resolve().parent
BU="beneficial_memory_usage"


def run(pairs,wires,found,attempted):
    assert len(pairs)==10 and all(len(v)==1 for v in found.values())
    jobs={(u,"ANCHOR"):w for digest,(w,u) in wires.items() if digest not in attempted}
    dest=ROOT/HERE.name
    private=dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    pin=dict(service=read_reference()[1],limits={"Judge":len(jobs)},protocol=sha((HERE/"PROTOCOL.md").read_bytes()),
             jobs=sorted(sha(w) for w in jobs.values()),reused=len(found))
    with (dest/"runner.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        frozen=private/"FROZEN.json"
        if frozen.exists():
            assert read(frozen)==pin
        else:
            frozen.write_text(json.dumps(pin))
        results={u:next(iter(v)) for u,v in found.items()}
        ledger=[]
        for (u,_),wire in sorted(jobs.items()):
            transport=dict(model="gpt-4.1",experiment=sha(pin),concurrency=1,spacing_seconds=3.2,
                           automatic_retries=0,stages={"Judge":{k:wire[k] for k in ("temperature","max_tokens")}})
            unit=dict(protocol_sha256=sha(transport),root_id=u,replicate=1,stage="Judge",method="ANCHOR")
            path=dest/"transport"/"visible"/sampling_key(unit)/"record.json"
            if not path.exists():
                sampler=UsageObservableSampler(dest/"transport",dict(protocol=transport,units=[dict(unit=unit,request=wire)]))
                try:
                    assert sampler.reference_sha==pin["service"]
                    try:
                        sampler.perform(unit,wire)
                    except (SamplingTransportError,RetainedSamplingAttempt):
                        if not path.exists():
                            raise
                finally:
                    sampler.close()
            receipt=read(path)
            assert receipt["unit"]==unit and read(path.with_name("request.json"))==wire
            ledger.append(receipt)
            if receipt["status"]=="OK":
                try:
                    results[u]=score(BU,read(path.with_name("response.json"))["answer"])["rating"]
                except (ValueError,TypeError,KeyError):
                    pass
        settled=dict(results=results,ledger=ledger)
        path=private/"SETTLED.json"
        if path.exists():
            assert read(path)==settled
        else:
            path.write_text(json.dumps(settled))
    rated=settled["results"]
    pairs_gpt=Counter((rated[u],p[2]) for u,p in pairs.items() if u in rated)
    missing=[p[2] for u,p in pairs.items() if u not in rated]
    delta=sum(n*(int(a==3)-int(b==3)) for (a,b),n in pairs_gpt.items())
    low=delta-sum(v==3 for v in missing)
    ledger=settled["ledger"]
    agreement=Counter()
    for u,(qa,qm,gm) in pairs.items():
        if u in rated:
            qdiff=int(qa==3)-int(qm==3)
            gdiff=int(rated[u]==3)-int(gm==3)
            agreement[f"{qdiff}/{gdiff}"]+=1
    print(json.dumps(dict(assigned=len(pairs),reused=len(found),previous_attempt_without_score=len(attempted)-len(found),
        new_requests=len(ledger),statuses=Counter(r["status"] for r in ledger),
        tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
        unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in ledger),
        matched_gpt_ratings={f"{a}/{b}":n for (a,b),n in sorted(pairs_gpt.items())},
        qwen_ratings=dict(Counter(f"{a}/{b}" for a,b,_ in pairs.values())),
        qwen_gpt_paired_directions=agreement,gpt_net_strict_range=[low,low+len(missing)]),indent=2))


if __name__=="__main__":
    audit=run_path(str(HERE.parent/"b2_diet_query_specialist_replay_v1/persist_utility_grader_overlap.py"))
    audit["analyze"](run)
