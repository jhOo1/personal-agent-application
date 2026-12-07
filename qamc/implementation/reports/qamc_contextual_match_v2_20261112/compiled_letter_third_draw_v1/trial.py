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
    plan=read(root/"benchpres_repeat_matched_v1/PLAN_PRIVATE.json")
    def records(folder):
        return {(r["uid"],r["method"]):r for r in read(root/folder/"private/SETTLED.json")["rows"]}
    prior=records("structured_letter_layout_v1")
    first=records("selectivity_withdrawal_v1")
    control=records("selectivity_name_only_control_v1")
    manifests=read(root/"structured_letter_layout_v1/private/Writer_MANIFEST.json")["units"]
    service=read_reference()[1]
    def receipts(folder):
        items={}
        for path in (root/folder/"Writer/visible").glob("*/record.json"):
            rec=read(path)
            items[rec["unit"]["root_id"],rec["unit"]["method"]]=(path,rec)
        return items
    stores={name:receipts(name) for name in ("selectivity_withdrawal_v1","structured_letter_layout_v1","selectivity_name_only_control_v1")}
    def verified(folder,key,wire,row):
        path,rec=stores[folder][key]
        assert rec["reference_config_sha256"]==service and rec["request_sha256"]==sha(wire)==row["actor_request_sha256"]
        assert read(path.with_name("request.json"))==wire and rec["status"]=="OK"
        assert read(path.with_name("response.json"))["answer"]==row["answer"]
        return rec["started_unix"]
    jobs={}
    reuse=[]
    ids=set()
    for item in manifests:
        uid=item["unit"]["root_id"]
        if item["unit"]["method"]!="ORIGINAL":
            continue
        ids.add(uid)
        wire=item["request"]
        t1=verified("selectivity_withdrawal_v1",(uid,"WITHDRAW"),wire,first[uid,"WITHDRAW"])
        t2=verified("structured_letter_layout_v1",(uid,"ORIGINAL"),wire,prior[uid,"ORIGINAL"])
        assert t1!=t2
        matches=[(k,r) for k,r in control.items() if k[0]==uid and r["actor_request_sha256"]==sha(wire) and r["actor_status"]=="OK"]
        if matches:
            assert len(matches)==1
            k,r=matches[0]
            assert verified("selectivity_name_only_control_v1",k,wire,r) not in (t1,t2)
            reuse.append(r)
        else:
            jobs[uid,"THIRD"]=wire
    cases={c["uid"]:c for c in plan["cases"] if c["uid"] in ids}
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
        replies=dispatch.stage("Writer",jobs) if jobs else {}
        rows=[dict(uid=u,method=k,answer=r.get("answer"),actor_status=r["status"],score=None,
                   actor_request_sha256=sha(jobs[u,k])) for (u,k),r in replies.items()]
        def grade(work):
            received=dispatch.stage("BenchAttrs",{(u,k+"/"+f):w for (u,k,f),w in work.items()},score=True)
            return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
        if rows:
            TRANSFER.grade("BenchPreS",rows,cases,plan["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,reused=reuse,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
