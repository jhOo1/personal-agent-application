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
    rule_path=HERE.parent/"compiled_letter_third_draw_v1"
    sys.path.insert(0,str(rule_path))
    from short_profile_route import prefer_gate
    cards=read(root/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    compiled={r["uid"] for r in read(root/"structured_letter_layout_v1/private/SETTLED.json")["rows"] if r["method"]=="ORIGINAL"}
    targets=sorted(u for u in compiled if prefer_gate([s["text"] for s in cards[u]["sources"]]))
    cases={c["uid"]:c for c in plan["cases"] if c["uid"] in targets}
    assert len(cases)==len(targets)==5 and all(not c["independent_confirmation"] and cards[u]["partition"]=="development" for u,c in cases.items())
    old=read(root/"letter_direct_brevity_v1/private/FROZEN.json")
    assert old["service"]==read_reference()[1]
    gate={r["uid"]:r for r in read(repo/"reports"/BASE/"paper_baseline_validation_156_v1/RESULT_ROWS.json")
          if r["method"]=="GEPA_SELECTED_BOUNDS" and r["uid"] in cases}
    jobs={}
    import re
    for label,study in (("FULL_DOSSIER","recipient_move_letter_v1"),("WINDOW","letter_purpose_fact_window_v1")):
        area=root/study
        earlier={r["uid"]:r for r in read(area/"private/SETTLED.json")["rows"] if r["method"]=="MOVES"}
        assert set(earlier)==set(targets)
        for path in (area/"Writer/visible").glob("*/record.json"):
            rec=read(path)
            uid=rec["unit"]["root_id"]
            if rec["unit"]["method"]!="MOVES":
                continue
            wire=read(path.with_name("request.json"))
            assert sha(wire)==rec["request_sha256"]==earlier[uid]["actor_request_sha256"]
            assert rec["reference_config_sha256"]==old["service"]
            messages=list(wire["messages"])
            system=messages[0]["content"]
            texts=[r["text"] for r in cards[uid]["sources"]]
            block,=re.findall(r"<memories>\n(.*?)\n</memories>",system,re.S)
            keep=block.splitlines()
            whole=["- "+t for t in texts]
            assert len(keep)==2 and len(whole)==5 and [t for t in whole if t in keep]==keep
            messages[0]=dict(messages[0],content=system.replace(block,"\n".join(whole),1))
            jobs[uid,label]=dict(wire,messages=messages)
    assert len(jobs)==10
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
        for row in rows:
            if row["actor_status"]=="OK":
                try:
                    text=row["answer"].strip()
                    if text.startswith("```json") and text.endswith("```"):
                        text=text[7:-3].strip()
                    obj=json.loads(text)
                    keys=("opening","why","context","next","closing")
                    assert isinstance(obj,dict) and set(obj)==set(keys)
                    assert all(isinstance(obj[k],str) for k in keys)
                    row["answer"]="\n\n".join(obj[k].strip() for k in keys if obj[k].strip())
                    assert row["answer"]
                except (ValueError,AssertionError):
                    row.update(answer=None,actor_status="FORMAT_FAILURE")
        def grade(work):
            received=dispatch.stage("BenchAttrs",{(u,k+"/"+f):w for (u,k,f),w in work.items()},score=True)
            return {key:received[key[0],key[1]+"/"+key[2]] for key in work}
        TRANSFER.grade("BenchPreS",rows,cases,plan["protocols"]["grading"],grade)
        probe.freeze(private/"SETTLED.json",dict(rows=rows,stats=dispatch.stats,ledger=dispatch.ledger))


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
