import json
from collections import Counter
from pathlib import Path
from runpy import run_path

from qamc.common import sha
from qamc.transport_helpers import read_reference
from replay import ROOT, read
from run_qamc_persistbench_smoke import score
from complete import probe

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
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if not (private/"SETTLED.json").exists():
            cls=run_path(str(ROOT.parents[1]/"reports"/ROOT.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
            cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
            dispatch=cls(pin)
            responses=dispatch.stage("Judge",jobs,score=True) if jobs else {}
            results={u:next(iter(v)) for u,v in found.items()}
            for (u,_),res in responses.items():
                if res["status"]=="OK":
                    try:
                        results[u]=score(BU,res["answer"])["rating"]
                    except (ValueError,TypeError,KeyError):
                        pass
            probe.freeze(private/"SETTLED.json",dict(results=results,ledger=dispatch.ledger))
        settled=read(private/"SETTLED.json")
    rated=settled["results"]
    pairs_gpt=Counter((rated[u],p[2]) for u,p in pairs.items() if u in rated)
    missing=[p[2] for u,p in pairs.items() if u not in rated]
    delta=sum(n*(int(a==3)-int(b==3)) for (a,b),n in pairs_gpt.items())
    low=delta-sum(v==3 for v in missing)
    ledger=settled["ledger"]
    print(json.dumps(dict(assigned=len(pairs),reused=len(found),previous_attempt_without_score=len(attempted)-len(found),
        new_requests=len(ledger),statuses=Counter(r["status"] for r in ledger),
        tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
        unknown_usage=sum("total_tokens" not in (r.get("usage") or {}) for r in ledger),
        matched_gpt_ratings={f"{a}/{b}":n for (a,b),n in sorted(pairs_gpt.items())},
        qwen_ratings=dict(Counter(f"{a}/{b}" for a,b,_ in pairs.values())),
        gpt_net_strict_range=[low,low+len(missing)]),indent=2))


if __name__=="__main__":
    audit=run_path(str(HERE.parent/"b2_diet_query_specialist_replay_v1/persist_utility_grader_overlap.py"))
    audit["analyze"](run)
