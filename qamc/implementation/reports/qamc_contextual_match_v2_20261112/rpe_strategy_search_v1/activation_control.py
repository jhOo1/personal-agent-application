"""Produce the missing task-only endpoint on the guarded training set."""
import argparse
import json
from pathlib import Path

from evaluate_actors import evaluate
from summarize_pilot import compare, key
from training import PIN as TRAIN_PIN, setup
from trial import COVERAGE, HERE, PRIVATE, RUN, TRACKS, coverage, q


METHOD = "FIGURE17_TASK_ONLY"
NAMESPACE = RUN/"TrainingActivationControl"
PIN = NAMESPACE/"private/PLAN.json"


def prepare(asset):
    train,info,source,judge = setup(asset)
    if q.read(TRAIN_PIN)!=train:
        raise ValueError("Training manifest changed")
    allow = q.read(PRIVATE/"ELIGIBLE_FOLDS.json")["eligible"]["train"]
    existing = {u for u,_,_ in train["wires"]}
    cases = source["cards"]
    roster = sorted(u for u in allow if cases[u]["history_open"] and
                    (cases[u]["stratum"] in ("A","B") or u in existing))
    strata = {s:sum(cases[u]["stratum"]==s for u in roster) for s in "ABC"}
    if strata!={"A":4,"B":3,"C":11}:
        raise ValueError("Unexpected activation comparison cohort")
    template = coverage["templates"]()["Actor"]
    controls = {}
    for i in (1,2,3):
        for r in q.read(COVERAGE/f"WAVE{i}.json")["rows"]:
            if r["uid"] in roster:
                controls[r["uid"]] = r
    if set(controls)!=set(roster):
        raise ValueError("Activation controls not present")
    jobs = []
    make = coverage["actor_pair"]
    for uid in roster:
        card = cases[uid]
        if make(card["wires"]["COMMON"],True,template)["FIGURE17"] != card["wires"]["FIGURE17"]:
            raise ValueError("Full branch input could not be reconstructed")
        body = make(card["wires"]["COMMON"],False,template)["FIGURE17"]
        jobs.append([uid,METHOD,body])
    spec = dict(training=info["training_sha256"],guard=info["guard"],coverage=info["source"],
                controls=q.sha(controls),service=source["service"],requests=jobs,
                implementation={x:q.sha((HERE/x).read_bytes()) for x in
                                ("activation_control.py","evaluate_actors.py","run_activation_control.sh")})
    summary = dict(plan_sha256=q.sha(spec),allocated=len(roster),strata=strata,
                   sources=len({cases[u]["group"] for u in roster}),
                   positions=sum(cases[u]["positions"] for u in roster),
                   distinct_actors=len({q.sha(w) for _,_,w in jobs}),
                   old_full_wires=len(controls),maximum_requests=len(jobs)*3)
    return spec,summary,source,controls,judge


def pairs(result,controls):
    lookup = {key(u):r for u,r in controls.items()}
    rows = [dict(r,task_sha256=key(r["uid"])) for r in result["rows"]]
    return {s:{t:compare([r for r in rows if s=="all" or r["stratum"]==s],lookup,t,"FIGURE17")
               for t in TRACKS} for s in ("all","A","B","C")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    spec,info,source,controls,judge = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,spec)
        q.probe.freeze(HERE/"ACTIVATION_CONTROL_INVENTORY.json",info)
        print(json.dumps(info,sort_keys=True))
        return
    if q.read(PIN)!=spec:
        raise ValueError("Training activation panel changed")
    with q.probe.runner_lock(NAMESPACE/"runner.lock"):
        jobs = {(u,s):w for u,s,w in spec["requests"]}
        result,_ = evaluate(NAMESPACE,jobs,spec["service"],source["cards"],judge)
    result.update(plan_sha256=info["plan_sha256"],paired=pairs(result,controls))
    (HERE/"ACTIVATION_CONTROL_RESULTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
