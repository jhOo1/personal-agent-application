"""Observe complete-answer behavior on the fixed training worksheets."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from annotate_conditions import PIN as SHEET_PIN
from audit_conditions import strict_scope
from behavior import OBSERVE, observation, request
from partition import task_input
from training import NAMESPACE as TRAINING, PIN as TRAIN_PIN, setup
from trial import ACTOR, HERE, RUN, TRACKS, coverage, q, support


STAGE = "ConstraintObservation"
NAMESPACE = RUN / "TrainingObservation"
PIN = NAMESPACE / "private/PLAN.json"
CONTROLS = ("COMMON", "FIGURE17")
AUDITED_WORKSHEETS = "1560b1c48df9f650eb6417b84e42b410e18d02aabe7b6003e36b7941acc82b73"


def prepare(asset):
    train, info, source, judge = setup(asset)
    if train != q.read(TRAIN_PIN):
        raise ValueError("Training input drift")
    sheet_plan = q.read(SHEET_PIN)
    sheets = q.read(SHEET_PIN.parent/"SETTLED.json")
    if (sheet_plan["training"] != info["training_sha256"] or sheet_plan["cards"].keys() != sheets.keys()):
        raise ValueError("Worksheet does not match this training cohort")
    omissions = strict_scope(sheets,AUDITED_WORKSHEETS)
    run_stage = support["stage"]
    run_stage.__globals__.update(RUN=TRAINING,PRIVATE=TRAIN_PIN.parent,DETAIL=ACTOR,FIGURE=TRACKS[1])
    wires = {(u,s):w for u,s,w in train["wires"]}
    realized = run_stage(ACTOR,wires,train["service"],False)
    if any(x["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for x in realized.values()):
        raise ValueError("Training Actors lack terminal receipts")
    seeds = sorted({s for _,s in wires})
    report_path = HERE/"TRAINING_SEEDS.json"
    if report_path.exists():
        summary = q.read(report_path)
        expected = {(r["task_sha256"],r["strategy"]):r["status"] for r in summary["rows"]}
        if summary["actor_unresolved"] or any(
                x["status"] != expected[q.sha([HERE.name,u]),s] for (u,s),x in realized.items()):
            raise ValueError("Training Actor ledger differs from settled report")

    control = {}
    for wave in sorted({source["cards"][u]["wave"] for u in sheets}):
        settled = q.read(coverage["RUN"]/f"Wave{wave}"/"private/SETTLED.json")
        for u,s,answer in settled["answers"]:
            if u in sheets:
                control[u,s] = answer
    cards, observations = {}, {}
    for uid, sheet in sheets.items():
        conditions = sheet["conditions"]
        cards[uid] = {"status":sheet["status"],"conditions":conditions,
                      "audited_subset":[m for m in (conditions or {}) if (uid,m) not in omissions]}
        if not conditions:
            continue
        task = task_input(source["cards"][uid])
        del task["source_evidence"],task["preference_use_policy"]
        template = judge(uid,"<answer>",TRACKS[0])
        for s in (*seeds,*CONTROLS):
            answer = control.get((uid,s)) if s in CONTROLS else realized[uid,s].get("answer")
            data = dict(task=task,conditions=list(conditions.values()),answer=answer)
            wire = request(template,OBSERVE,data) if answer else None
            observations[uid,s] = {"wire":wire,"answer":answer}
    return {"training":info["training_sha256"],"worksheets":q.sha(sheets),"service":train["service"],
            "strategies":[*seeds,*CONTROLS],"cards":cards,
            "assignments":[[u,s,o] for (u,s),o in observations.items()],
            "implementation":{f:q.sha((HERE/f).read_bytes()) for f in
                              ("observe_conditions.py","audit_conditions.py")}}


def observe(plan, namespace=NAMESPACE):
    run_stage = support["stage"]
    run_stage.__globals__.update(RUN=namespace,PRIVATE=namespace/"private",DETAIL=STAGE,FIGURE=TRACKS[1])
    assignments = {(u,s):o for u,s,o in plan["assignments"]}
    calls = run_stage(STAGE,{k:o["wire"] for k,o in assignments.items() if o["wire"]},plan["service"],True)
    rows = []
    traces = []
    counters = defaultdict(Counter)
    audited = defaultdict(Counter)
    for (uid, strategy), item in assignments.items():
        conditions = plan["cards"][uid]["conditions"]
        response = calls.get((uid,strategy),{"status":"NO_ANSWER"})
        status = response["status"]
        answer = item["answer"]
        mark = observation(response["answer"],answer,conditions) if status=="OK" else None
        if status=="OK" and mark is None:
            status = "INVALID"
        if mark is None:
            outcomes = Counter({"UNKNOWN":len(conditions)})
        else:
            outcomes = Counter(o["status"] for o in mark["outcomes"].values())
        retained = plan["cards"][uid]["audited_subset"]
        strict = Counter((mark["outcomes"][m]["status"] if mark else "UNKNOWN") for m in retained)
        c = counters[strategy]
        c.update(outcomes)
        c["allocated_conditions"] += len(conditions)
        c["allocated_tasks"] += 1
        c["valid_tasks"] += mark is not None
        c["delivered_tasks"] += bool(mark and mark["delivery"]=="DELIVERED")
        c["tasks_with_violation"] += bool(outcomes["VIOLATED"])
        a = audited[strategy]
        a.update(strict)
        a["allocated_conditions"] += len(retained)
        a["allocated_tasks"] += bool(retained)
        a["tasks_with_violation"] += bool(strict["VIOLATED"])
        row = dict(task_sha256=q.sha([HERE.name,uid]),strategy=strategy,
                   status=status, outcomes=outcomes, audited_subset=strict,
                   delivery=mark["delivery"] if mark else None)
        rows.append(row)
        traces.append([uid,strategy,{"status":status,"mark":mark}])
    ledger = [q.read(p) for p in namespace.glob("*/visible/*/record.json")]
    summary = dict(observation_sha256=q.sha(plan),design="automated evidence-anchored behavior",
                   worksheet_card_status=Counter(row["status"] for row in plan["cards"].values()),
                   strategies=dict(counters),audited_subset=dict(audited),rows=rows,
                   transport=Counter(r["status"] for r in ledger),physical=len(ledger),
                   known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
                   unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger))
    return traces,summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        n = sum(bool(o["wire"]) for _,_,o in plan["assignments"])
        print(json.dumps(dict(observation_sha256=q.sha(plan), logical_judges=n, requests_at_freeze=0)))
    else:
        if q.read(PIN)!=plan:
            raise ValueError("Observation roster drift")
        with q.probe.runner_lock(NAMESPACE/"runner.lock"):
            readout = HERE/"TRAINING_BEHAVIOR.json"
            if (PIN.parent/"SETTLED.json").exists() and readout.exists():
                snapshot = q.read(readout)
                if snapshot["observation_sha256"]!=q.sha(plan):
                    raise ValueError("Settled observation is for a different manifest")
                print(json.dumps({k:v for k,v in snapshot.items() if k!="rows"},sort_keys=True))
                return
            traces, summary = observe(plan)
            if not any(r["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for r in summary["rows"]):
                q.probe.freeze(PIN.parent/"SETTLED.json",traces)
        (HERE/"TRAINING_BEHAVIOR.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:v for k,v in summary.items() if k!="rows"},sort_keys=True))


if __name__ == "__main__":
    main()
