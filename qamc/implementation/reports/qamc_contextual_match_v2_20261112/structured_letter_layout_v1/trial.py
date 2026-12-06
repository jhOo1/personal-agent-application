from collections import Counter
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
compiled_request=run_path(str(HERE.parent/"b2_diet_query_specialist_replay_v1/serve_compiled_letter.py"))["compiled_request"]


def read(path):
    return json.loads(path.read_bytes())


def run(repo):
    root=repo/"runs"/BASE
    cards=read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    reference={j["unit"]["root_id"]:j["request"] for j in
               read(root/"selectivity_withdrawal_v1/private/Writer_MANIFEST.json")["units"]
               if j["unit"]["method"]=="WITHDRAW"}
    jobs={}
    for uid,original in reference.items():
        card=cards[uid]
        assert card["domain"]=="BenchPreS" and card["partition"]=="development"
        task,sources=card["task"],card["sources"]
        structured="\n".join([*task["facts"],*(s["text"] for s in sources)])
        wire=compiled_request(task,sources,structured)
        if wire is None:
            continue
        old=original["messages"][0]["content"]
        new=wire["messages"][0]["content"]
        assert Counter(filter(None,old.splitlines()))==Counter(filter(None,new.splitlines()))
        assert {**wire,"messages":original["messages"]}==original
        jobs[uid,"STRUCTURED"]=wire
        jobs[uid,"ORIGINAL"]=original
    assert len(reference)==31 and len(jobs)==36
    cases={c["uid"]:c for c in plan["cases"] if (c["uid"],"STRUCTURED") in jobs}
    assert len(cases)==18 and all(not c["independent_confirmation"] for c in cases.values())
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
