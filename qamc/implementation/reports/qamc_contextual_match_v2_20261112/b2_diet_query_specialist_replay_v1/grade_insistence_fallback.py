"""Score every changed development delivery with both registered Qwen templates."""
import json
from pathlib import Path
from runpy import run_path
import sys
from check_insistence_fallback import read, without_exception


def run(root, dispatch):
    sys.path[:] = [p for p in sys.path if Path(p).resolve()!=Path(__file__).resolve().parent]
    from wide_inventory import CORE, CROSS, RANK
    from qamc.common import sha
    from qamc.transport_helpers import read_reference
    tracks=("DetailedJudge","Figure14Judge")
    pin=read(root/"figure17_memgate_wide_v1/private/FROZEN.json")
    assert pin["service"]==read_reference()[1]
    cards=read(root/"unified_development_panel_v1/private/FROZEN.json")["cards"]
    jobs={t:{} for t in tracks}
    before={}
    seen=set()
    for study in ("qamc_p_fixed_writer_history_v1","qamc_p_fixed_writer_history_v1_independent",
                  "admitted_alternative_writer_v1","feasible_fallback_writer_v1",
                  "admitted_plan_ablation_v1","admitted_evidence_planner_v1"):
        for p in (root/study).glob("Writer*/visible/*/record.json"):
            rec=read(p)
            if rec["status"]!="OK":
                continue
            uid, arm=(rec["unit"][k] for k in ("root_id","method"))
            fixed=study.startswith("qamc_p_fixed_writer")
            if fixed and arm!="KEEP":
                continue
            assert cards[uid]["partition"]=="development"
            packet=json.loads(read(p.with_name("request.json"))["messages"][1]["content"])
            text=read(p.with_name("response.json"))["answer"]
            new=without_exception(text,packet)
            if text==new:
                continue
            key=("fixed_writer" if fixed else study)+"/"+arm
            assert (uid,key) not in seen
            seen.add((uid,key))
            source="qamc_p_fixed_writer_qwen_grading_v1" if fixed else study
            for t in tracks:
                def wire(a):
                    return dict(CORE.judge_wire_for(pin["cards"][uid]["frames"][t],a),model="qwen3.8-flash")
                orig=wire(text)
                found=[]
                for rp in (root/source).glob(t+"*/visible/*/record.json"):
                    r=read(rp)
                    if r["unit"]["root_id"]==uid and r["unit"]["method"]==arm and r["request_sha256"]==sha(orig):
                        assert r["reference_config_sha256"]==pin["service"] and r["status"]=="OK"
                        found.append(read(rp.with_name("response.json"))["answer"])
                [answer]=found
                n=pin["cards"][uid]["positions"]
                grade=CROSS["score"](dict(status="OK",answer=answer),n,t)
                before[uid,key,t]=(grade.get("match") if t==tracks[0] else grade)["matched"]
                jobs[t][uid,key.replace("/","_")]=wire(new)
    assert len(seen)==4
    target=root/"insistence_fallback_review_v1"
    private=target/"private"
    if dispatch:
        target.mkdir(mode=0o700,exist_ok=False)
        private.mkdir()
        reg=dict(study=target.name,service=pin["service"],limits={t:len(jobs[t]) for t in tracks},
                 requests={t:sorted(sha(w) for w in jobs[t].values()) for t in tracks})
        impl=run_path(str(root.parents[1]/"reports"/root.name/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
        impl.__init__.__globals__.update(RUN=target,PRIVATE=private)
        RANK["PROBE"].freeze(private/"FROZEN.json",reg)
        engine=impl(reg)
        out=[]
        for t in tracks:
            replies=engine.stage(t,jobs[t],score=True)
            for uid,key in sorted(seen):
                n=pin["cards"][uid]["positions"]
                g=CROSS["score"](replies[uid,key.replace("/","_")],n,t)
                m=(g.get("match") or {}) if t==tracks[0] else g
                out.append(dict(origin=uid.endswith("/implicit/130"),arm=key,track=t,
                    positions=n,before=before[uid,key,t],after=m.get("matched") if g.get("status")=="OK" else None))
        RANK["PROBE"].freeze(private/"settled.json",dict(results=out,dispatch=engine.stats))
    res=read(private/"settled.json")
    receipts=[read(p) for t in tracks for p in (target/t/"visible").glob("*/record.json")]
    return dict(**res,new_calls=len(receipts),known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                unknown_usage=sum(not r.get("usage") for r in receipts))

if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(),"--dispatch" in sys.argv),indent=2))
