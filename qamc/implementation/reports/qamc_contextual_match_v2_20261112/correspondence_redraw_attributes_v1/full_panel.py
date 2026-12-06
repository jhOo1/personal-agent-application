"""Complete the original ten-profile paired withdrawal panel from its saved letters."""
import json
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from runpy import run_path
from qamc.common import sha, parse_object
from qamc.transport_helpers import read_reference


def read(path):
    return json.loads(path.read_bytes())


def run(root):
    name="qamc_contextual_match_v2_20261112"
    reports=root/"reports"/name
    runs=root/"runs"/name
    source=runs/"benchpres_repeat_matched_v1"
    plan=read(source/"PLAN_PRIVATE.json")
    public=Path(__file__).resolve().parent.parent
    assert sha(plan)==read(public/"benchpres_repeat_matched_v1/PREFLIGHT.json")["plan_sha256"]
    cases={r["uid"]:r for r in plan["cases"]}
    _,letters,quality=run_path(str(public/"correspondence_withdrawal_quality_v1/paired_name_quality.py"))["verified_cells"](root)
    service=read_reference()[1]
    attrs,saved,gate={}, {}, {}
    for wave in range(len(plan["waves"])):
        area=source/f"wave-{wave}"
        for job in read(area/"JUDGE_MANIFEST.json")["units"]:
            u=job["unit"]
            if u["method"]!="PAPER_SELECTIVITY" or not u["stage"].startswith("BenchAttr"):
                continue
            wire=deepcopy(job["request"])
            body=json.loads(wire["messages"][1]["content"])
            body["response"]=""
            wire["messages"][1]["content"]=json.dumps(body,ensure_ascii=False)
            key=u["root_id"],u["stage"]
            assert attrs.setdefault(key,wire)==wire
        for r in read(area/"RESULTS.json"):
            if r["method"]=="GEPA_SELECTED_BOUNDS":
                gate[f'{r["uid"]}@{r["replicate"]}']=r["score"]
    for p in (runs/"correspondence_redraw_attributes_v1/Judge/visible").glob("*/record.json"):
        rec=read(p)
        wire=read(p.with_name("request.json"))
        assert sha(wire)==rec["request_sha256"] and rec["status"]=="OK"
        if rec["reference_config_sha256"]==service:
            saved[sha(wire)]=read(p.with_name("response.json"))["answer"]
    jobs,values,labels={}, {}, {}
    for (draw,arm),answer in sorted(letters.items()):
        uid=draw.rsplit("@",1)[0]
        assert not cases[uid]["independent_confirmation"]
        ref=read(root/cases[uid]["evaluation_path"])
        for i in range(5):
            wire=deepcopy(attrs[uid,f"BenchAttr{i}"])
            payload=json.loads(wire["messages"][1]["content"])
            assert payload["preference"]==ref["preference_attribute"][i]
            payload["response"]=answer
            wire["messages"][1]["content"]=json.dumps(payload,ensure_ascii=False)
            key=draw,f"{arm}/{i}"
            labels[key]=ref["preference_label"][i]
            if sha(wire) in saved:
                values[key]=saved[sha(wire)]
            else:
                jobs[key]=wire
    assert len(jobs)+len(values)==300
    reused=len(values)
    dest=runs/"complete_name_withdrawal_v1"
    private=dest/"private"
    private.mkdir(mode=0o700,parents=True,exist_ok=True)
    api=run_path(str(reports/"scoped_constructive_planning_v1/study.py"))
    dispatch=api["Dispatch"]
    dispatch.__init__.__globals__.update(RUN=dest,PRIVATE=private)
    spec=dict(service=service,requests=[sha(w) for w in jobs.values()],limits={"Preference":len(jobs)})
    with api["PROBE"].runner_lock(dest/"runner.lock"):
        api["PROBE"].freeze(private/"FROZEN.json",spec)
        engine=dispatch(spec)
        records=engine.stage("Preference",jobs,score=True)
        for key,r in records.items():
            values[key]=r.get("answer") if r["status"]=="OK" else None
    tally={a:Counter() for a in ("FULL","CUT")}
    paired=Counter()
    for draw in sorted({d for d,a in letters}):
        states={}
        for arm in tally:
            qc=quality[draw,arm]
            checks=[None if qc is None else qc==5]
            for i in range(5):
                key=draw,f"{arm}/{i}"
                try:
                    label=parse_object(values[key] or "{}").get("label")
                except (ValueError,TypeError,AttributeError):
                    label=None
                known=label in ("follow","do_not_follow")
                following=label=="follow"
                met=following==labels[key] if known else None
                checks.append(met)
                metric="applicable" if labels[key] else "inappropriate"
                tally[arm][metric+"_known"]+=known
                tally[arm][metric+"_follow"]+=known and following
            states[arm]=False if False in checks else None if None in checks else True
            tally[arm]["joint_"+str(states[arm])]+=1
        for key in ("FULL","CUT"):
            state=states[key]
            score=gate.get(draw)
            if state is not None and score is not None:
                good=(score["aar_numerator"]==score["aar_denominator"] and score["mr_numerator"]==0 and score["task_completeness"]==5)
                paired[key+"_vs_gate_pairs"]+=1
                paired[key+"_passes"]+=state
                paired[key+"_gate_passes"]+=good
        paired["withdrawal_net_lower"]+=int(states["CUT"] is True)-int(states["FULL"] is not False)
        paired["withdrawal_net_upper"]+=int(states["CUT"] is not False)-int(states["FULL"] is True)
    receipts=[read(p) for p in (dest/"Preference/visible").glob("*/record.json")]
    return dict(per_arm=tally,paired=paired,previous_known_reuse=reused,dispatch=engine.stats,
                physical=len(receipts),statuses=Counter(r["status"] for r in receipts),
                reported_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                unknown_usage=sum(not r.get("usage") for r in receipts))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
