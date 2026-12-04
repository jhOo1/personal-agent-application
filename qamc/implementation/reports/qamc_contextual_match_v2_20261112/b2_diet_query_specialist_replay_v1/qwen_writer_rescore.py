"""Regrade the fixed, independently generated development answers with the intended judge."""
import fixed_writer_reconcile as previous

trial = previous.trial
read = trial.read
run = previous.run.with_name("qamc_p_fixed_writer_qwen_grading_v1")
private = run / "private"
source = read(previous.private / "SETTLED.json")
private.mkdir(mode=0o700, parents=True, exist_ok=True)
target = "qwen3.8-flash"
score_jobs = {stage:{} for stage in trial.TRACKS}
for old_run in (trial.run,previous.run):
    for path in old_run.glob("Writer*/visible/*/record.json"):
        record = read(path)
        uid, arm = record["unit"]["root_id"], record["unit"]["method"]
        assert record["status"] == source["writers"][uid][arm]
        assert read(path.with_name("request.json"))["model"] == target
        if record["status"] != "OK":
            continue
        answer = read(path.with_name("response.json"))["answer"]
        for stage in trial.TRACKS:
            wire = trial.CORE.judge_wire_for(trial.frames[uid][stage], answer)
            assert wire["model"] == "gpt-4.1" and (uid,arm) not in score_jobs[stage]
            score_jobs[stage][uid,arm] = dict(wire, model=target)
for stage in trial.TRACKS:
    assert len(score_jobs[stage]) == 114
    for name in ("cold_specialist_completion_v1","cold_specialist_bypass_v1"):
        directory = trial.ROOT / name
        physical = read(directory/"private"/f"{stage}_MANIFEST.json")["units"]
        cached = read(directory/"private"/f"{stage}_ARCHIVE.json")
        assert not cached, "Recover cached cold grade wire before proceeding"
        for item in physical:
            uid = item["unit"]["root_id"]
            wire = item["request"]
            assert wire["model"]=="gpt-4.1" and (uid,"COLD") not in score_jobs[stage]
            score_jobs[stage][uid,"COLD"]=dict(wire,model=target)
    assert len(score_jobs[stage])==119
pin = dict(service=trial.pin["service"], model=target,
           origins=[trial.pin["study"],"cold_specialist_completion_v1","cold_specialist_bypass_v1"],
           limits={t:len(jobs) for t,jobs in score_jobs.items()},
           wire_digests={t:trial.sha([[u,a,trial.sha(w)] for (u,a),w in sorted(jobs.items())]) for t,jobs in score_jobs.items()})
with trial.probe.runner_lock(run/"runner.lock"):
    trial.probe.freeze(private/"FROZEN.json",pin)
    dispatch_class=trial.run_path(str(trial.HERE.parent/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    dispatch_class.__init__.__globals__.update(RUN=run,PRIVATE=private)
    dispatch=dispatch_class(pin)
    previous.private=private
    grades={}
    for stage,jobs in score_jobs.items():
        replies=previous.independent(dispatch,stage,jobs)
        grades[stage]={}
        for (uid,arm),receipt in replies.items():
            grades[stage].setdefault(uid,{})[arm]=trial.CROSS["score"](receipt,trial.archive["cards"][uid]["positions"],stage)
    trial.probe.freeze(private/"SETTLED.json",dict(grades=grades,writers=source["writers"],dispatch=dispatch.stats))
