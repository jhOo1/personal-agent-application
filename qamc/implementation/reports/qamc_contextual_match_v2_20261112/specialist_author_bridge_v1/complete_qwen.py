"""Complete the Qwen reference panel once; use archived first draws wherever available."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
import json
from qamc.transport_helpers import read_reference

HERE=Path(__file__).resolve().parent
with redirect_stdout(StringIO()):
    import qwen_reference as q
research=HERE.parent
scope=run_path(str(research/"scoped_constructive_planning_v1/study.py"))
dispatch_type=scope["Dispatch"]
probe=scope["PROBE"]
run=q.trace.ROOT/"specialist_qwen35_completion_v1"
private=run/"private"
private.mkdir(parents=True,mode=0o700,exist_ok=True)
dispatch_type.__init__.__globals__.update(RUN=run,PRIVATE=private)
def digest(wire):
    return q.trace.sha(wire)
with probe.runner_lock(run/"runner.lock"):
    path=private/"FROZEN.json"
    if not path.exists():
        fresh=sorted((u,a,digest(w)) for (u,a),w in q.missing_jobs.items())
        assert len(fresh)==len({h for _,_,h in fresh})==17
        pin={"service":q.service,"parent":digest(q.pin),"fresh":fresh,
             "limits":{"Figure14Judge":len(fresh)},"archived":{h:ls[0] for h,ls in q.hits.items()}}
        probe.freeze(path,pin)
    pin=q.trace.READ(path)
    assert pin["parent"]==digest(q.pin) and pin["service"]==read_reference()[1]
    fresh={(u,a):q.jobs[u,a] for u,a,h in pin["fresh"] if digest(q.jobs[u,a])==h}
    assert len(fresh)==len(pin["fresh"])
    settled=private/"SETTLED.json"
    if not settled.exists():
        dispatch=dispatch_type(pin)
        replies=dispatch.stage("Figure14Judge",fresh,score=False)
        probe.freeze(settled,{"ledger":dispatch.ledger,"receipts":[[u,a,r["status"]] for (u,a),r in replies.items()]})
    result=q.trace.READ(settled)
    q.hits={h:[ref] for h,ref in pin["archived"].items()}
    for u,a,status in result["receipts"]:
        wire=fresh[u,a]
        h=digest(wire)
        p=q.trace.stage_file(run,"Figure14Judge",u,a,h)
        assert q.trace.READ(p)["status"]==status
        q.hits[h]=[{"path":str(p.relative_to(q.trace.REPO))}]
    summary=q.evaluate(0)
    legacy={u for u,a,h in q.pin["rows"] if h in q.pin["first"]}
    clean=set(q.positions)-legacy
    print(json.dumps({"fresh_service_comparison_roster":q.evaluate(0,clean),"frozen_tasks":len(q.positions),"position_allocation":sum(q.positions.values()),
                      "reused":len(pin["archived"]),"new_physical":len(result["ledger"]),
                      "tokens":sum(r["usage"]["total_tokens"] for r in result["ledger"]),
                      "statuses":dict(q.Counter(r["status"] for r in result["ledger"])),
                      "result":summary},indent=2))
