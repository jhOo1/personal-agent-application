"""Measure a qualified stronger backbone on identical Figure 17 Actor wires."""
import argparse
import json
from pathlib import Path

from evaluate_actors import evaluate
from summarize_pilot import compare, key, match
from training import PIN as TRAIN_PIN, setup
from trial import COVERAGE, HERE, RUN, TRACKS, q


MAX = "qwen3.8-max"
FLASH = "qwen3.8-flash"
METHOD = "FIGURE17_MAX"
NAMESPACE = RUN / "Figure17Max"
PIN = NAMESPACE / "private/PLAN.json"


def prepare(asset):
    train, info, source, judge = setup(asset)
    if train != q.read(TRAIN_PIN):
        raise ValueError("Training pin mismatch")
    uids = sorted({u for u,_,_ in train["wires"]})
    controls = {}
    for wave in range(1,4):
        for r in q.read(COVERAGE/f"WAVE{wave}.json")["rows"]:
            if r["uid"] in uids:
                controls[r["uid"]] = r
    if set(controls)!=set(uids):
        raise ValueError("Missing fixed Flash wave")
    requests = []
    for uid in uids:
        original = source["cards"][uid]["wires"]["FIGURE17"]
        if original["model"] != FLASH:
            raise ValueError("Unexpected baseline backbone")
        requests.append([uid,METHOD,dict(original,model=MAX)])
    plan = dict(training=info["training_sha256"], source=info["source"],service=train["service"],
                contents={n:q.sha((HERE/n).read_bytes()) for n in
                          ("backbone.py","evaluate_actors.py","run_backbone.sh")},
                controls_sha256=q.sha(controls), requests=requests)
    return plan,source,controls,judge


def paired(result, controls):
    lookup = {key(u):r for u,r in controls.items()}
    rows = [{**r,"task_sha256":key(r["uid"])} for r in result["rows"]]
    split = {"all":rows,"open":[r for r in rows if r["history_open"]],
             "closed":[r for r in rows if not r["history_open"]],
             **{s:[r for r in rows if r["stratum"]==s] for s in "ABC"}}
    joint = [r for r in rows
             if all(match(r["scores"],r["positions"],t) is not None and
                    match(lookup[r["task_sha256"]]["methods"]["FIGURE17"]["scores"],r["positions"],t) is not None
                    for t in TRACKS)]
    return {
        "dual_common_tasks":len(joint),
        "dual_common_positions":sum(r["positions"] for r in joint),
        "strata":{label:{t:compare(group,lookup,t,"FIGURE17") for t in TRACKS}
                  for label,group in split.items()},
        "dual_common":{t:compare(joint,lookup,t,"FIGURE17") for t in TRACKS},
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan,source,controls,judge = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        n = len(plan["requests"])
        report = dict(plan_sha256=q.sha(plan),tasks=n,maximum_actors=n,maximum_adjacent_scores=2*n,
                      archived_flash_controls=n,requests_at_freeze=0,training=plan["training"])
        q.probe.freeze(HERE/"BACKBONE_INVENTORY.json",report)
        print(json.dumps(report,sort_keys=True))
    else:
        if q.read(PIN)!=plan:
            raise ValueError("Backbone freeze drift")
        jobs = {(u,s):w for u,s,w in plan["requests"]}
        with q.probe.runner_lock(NAMESPACE/"runner.lock"):
            result,_ = evaluate(NAMESPACE,jobs,plan["service"],source["cards"],judge)
        result.update(plan_sha256=q.sha(plan),paired=paired(result,controls))
        (HERE/"BACKBONE_RESULTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
