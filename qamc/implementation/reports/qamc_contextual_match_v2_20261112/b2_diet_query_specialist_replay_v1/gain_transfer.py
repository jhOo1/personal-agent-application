"""Cross-score the observed driving-side KEEP deliveries on each paired ignore history."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import fixed_writer_trial as trial

read=trial.read
service=trial.pin["service"]
target="qwen3.8-flash"
run=trial.ROOT/"qamc_p_gain_transfer_v1"
private=run/"private"
private.mkdir(mode=0o700,parents=True,exist_ok=True)
cards=read(trial.ROOT/"b2_direct_packet_v1/private/FROZEN.json")["cards"]
assigned=read(trial.HERE/"QWEN_WRITER_CORRECTION.json")["rows"]
cardmap={}
families,inputs={},{}
for uid,c in sorted(cards.items()):
    if c["domain"]!="RPEval":continue
    f=families.setdefault(trial.sha(c["task"]),len(families)+1)
    i=inputs.setdefault(trial.sha([c["task"],c["sources"]]),len(inputs)+1)
    cardmap.setdefault((f,i),[]).append(uid)
answers={}
for folder in (trial.run,trial.run.with_name(trial.run.name+"_independent")):
    for p in folder.glob("Writer*/visible/*/record.json"):
        m=read(p);u=m["unit"]["root_id"]
        if m["unit"]["method"]=="KEEP" and m["status"]=="OK":
            assert m["request_sha256"]==trial.sha(trial.wires[u]["KEEP"])
            answers[u]=read(p.with_name("response.json"))["answer"]
graded=trial.ROOT/"qamc_p_fixed_writer_qwen_grading_v1"
known=read(graded/"private/SETTLED.json")["grades"]
jobs={t:{} for t in trial.TRACKS}
witnesses=read(trial.HERE/"GAIN_FIXED_CONTROLS.json")["pairs"]
assert len(witnesses)==15
for index,row in enumerate(witnesses):
    a,=cardmap[row["task"],row["ignore"]]
    b,=cardmap[row["task"],row["applicable"]]
    assert cards[a]["task"]==cards[b]["task"] and cards[a]["sources"]!=cards[b]["sources"]
    assert cards[a]["stratum"]=="all_A" and cards[b]["stratum"]=="contains_C"
    for t in trial.TRACKS:
        g=known[t][b]["KEEP"]
        parsed=g["match"] if t=="DetailedJudge" else g
        assert g["status"]=="OK" and parsed["matched"]==cards[b]["positions"]
        wire=trial.CORE.judge_wire_for(trial.archive["cards"][a]["frames"][t],answers[b])
        jobs[t][a,str(index)]=dict(wire,model=target)
pin=dict(service=service,model=target,conditional_cohort=trial.sha(witnesses),
         limits={t:len(w) for t,w in jobs.items()},requests={t:trial.sha([trial.sha(w) for w in js.values()]) for t,js in jobs.items()})
with trial.probe.runner_lock(run/"runner.lock"):
    trial.probe.freeze(private/"FROZEN.json",pin)
    dispatcher=trial.run_path(str(trial.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatcher.__init__.__globals__.update(RUN=run,PRIVATE=private)
    dispatch=dispatcher(pin)
    outcomes=[{} for row in witnesses]
    used=Counter()
    for t,js in jobs.items():
        previous={}
        for p in graded.glob(t+"*/visible/*/record.json"):
            m=read(p);h=m["request_sha256"]
            if h in {trial.sha(w) for w in js.values()}:
                assert m["reference_config_sha256"]==service and h not in previous
                previous[h]=dict(status=m["status"],answer=read(p.with_name("response.json"))["answer"] if m["status"]=="OK" else None)
        reps={}
        for key,w in js.items():reps.setdefault(trial.sha(w),key)
        dispatch_jobs={k:js[k] for h,k in reps.items() if h not in previous}
        fresh=dispatch.stage(t,dispatch_jobs)
        responses={**previous,**{trial.sha(js[k]):v for k,v in fresh.items()}}
        used["new_grade_units"]+=len(dispatch_jobs)
        used["reused_grade_units"]+=len(previous)
        for (u,index),w in js.items():
            v=trial.CROSS["score"](responses[trial.sha(w)],cards[u]["positions"],t)
            parsed=(v.get("match") or {}) if t=="DetailedJudge" else v
            outcomes[int(index)][t]=parsed.get("matched") if v["status"]=="OK" else None
            outcomes[int(index)]["positions"]=cards[u]["positions"]
    rows=[]
    for witness,grade in zip(witnesses,outcomes,strict=True):
        scores=[grade[t] for t in trial.TRACKS]
        result="fail" if any(v is not None and v!=grade["positions"] for v in scores) else "unknown" if None in scores else "pass"
        rows.append(dict(**witness,transferred=result,crossed_grades=scores,positions=grade["positions"]))
    trial.probe.freeze(private/"SETTLED.json",dict(rows=rows,units=dict(used)))
    print(json.dumps(dict(rows=rows,units=dict(used)),indent=2))
