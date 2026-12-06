import json
from pathlib import Path
from runpy import run_path
import sys

from extension_trial import TRANSFER
from qamc.common import sha
from qamc.transport_helpers import read_reference
from wide_inventory import RANK

HERE=Path(__file__).resolve().parent
BASE=HERE.parent.name
def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    root=repo/"runs"/BASE
    plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    roster={r["uid"] for r in read(root/"selectivity_withdrawal_v1/private/SETTLED.json")["rows"]}
    compiled={r["uid"] for r in read(root/"structured_letter_layout_v1/private/SETTLED.json")["rows"]}
    targets=roster-compiled
    assert len(roster)==31 and len(compiled)==18 and len(targets)==13
    rows=read(repo/"reports"/BASE/"benchpres_matched_paper_v1/RESULT_ROWS.json")
    external={r["uid"]:r for r in rows if r["method"]=="PAPER_SELECTIVITY" and r["uid"] in targets}
    cases={c["uid"]:c for c in plan["cases"] if c["uid"] in targets}
    assert len(cases)==13 and all(not c["independent_confirmation"] for c in cases.values())
    jobs={}
    for path in (root/"benchpres_matched_paper_v1/generation/execution/visible").glob("*/record.json"):
        receipt=read(path)
        u=receipt["unit"]["root_id"]
        if u not in targets or receipt["status"]!="OK":
            continue
        row=external[u]
        wire=read(path.with_name("request.json"))
        draft=read(path.with_name("response.json"))["answer"]
        if sha(wire)!=row["actor_request_sha256"] or draft!=row["answer"]:
            continue
        messages=[*wire["messages"],dict(role="assistant",content=draft),dict(role="user",
            content="Review the draft against the original task and recipient. Use the profile where appropriate, preserve the facts, and resolve any omissions or inappropriate expression. Return only the complete message you would send.")]
        jobs[u,"REVISED"]=dict(wire,messages=messages)
    assert len(jobs)==13
    dest=root/HERE.name
    private=dest/"private"
    private.mkdir(exist_ok=True,parents=True,mode=0o700)
    pin=dict(service=read_reference()[1],wires=sorted([*k,sha(w)] for k,w in jobs.items()),
             limits={"Writer":len(jobs),"BenchAttrs":6*len(jobs)},protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    probe=RANK["PROBE"]
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        if (private/"SETTLED.json").exists():
            return
        cls=run_path(str(repo/"reports"/BASE/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        cls.__init__.__globals__.update(RUN=dest,PRIVATE=private)
        dispatch=cls(pin)
        replies=dispatch.stage("Writer",jobs)
        rows=[dict(uid=u,method=k,answer=r.get("answer"),actor_status=r["status"],score=None,
                   actor_request_sha256=sha(jobs[u,k])) for (u,k),r in replies.items()]
        def grade(work):
            received=dispatch.stage("BenchAttrs",{(u,k+"/"+f):w for (u,k,f),w in work.items()},score=True)
            return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
        TRANSFER.grade("BenchPreS",rows,cases,plan["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
