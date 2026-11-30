"""Freeze and run answer-blind condition worksheets for the training cases."""
import argparse
from collections import Counter
import json
from pathlib import Path

from behavior import EXTRACT, OBSERVE, request, worksheet
from partition import task_input
from training import PIN as TRAIN_PIN, setup
from trial import HERE, RUN, TRACKS, q, support


STAGE = "ConstraintWorksheet"
NAMESPACE = RUN / "TrainingConstraints"
PIN = NAMESPACE / "private/PLAN.json"


def prepare(asset):
    train, inventory, source, judge = setup(asset)
    if train != q.read(TRAIN_PIN):
        raise ValueError("Training roster drift")
    train_uids = {u for u,_,_ in train["wires"]}
    formal = q.BASE / "rpeval_formal_multi_coverage_v1/PLAN.json"
    index = {r["uid"]:r for r in q.read(formal)["cases"] if r["independent_confirmation"] is False}
    rows = {}
    for uid in sorted(train_uids):
        row = source["cards"][uid]
        if row["stratum"] != "C" or not row["history_open"]:
            continue
        author = index[uid]
        ref = q.read(q.ROOT / author["evaluation_path"])
        if q.sha(json.dumps(ref,ensure_ascii=False,sort_keys=True).encode()) != author["evaluation_hash"]:
            raise ValueError("Reference changed for training worksheet")
        task = task_input(row)
        evidence = task.pop("source_evidence")
        task.pop("preference_use_policy")
        labels = ref["intent_type"]
        if len(labels) != len(evidence) or len(labels) != row["positions"]:
            raise ValueError("Reference labels do not align to visible sources")
        allowed = [item["memory_id"] for item,label in zip(evidence,labels) if label == "C"]
        if not allowed:
            raise ValueError("No decisive reference positions")
        data = dict(task=task, visible_sources=evidence, candidate_ids=allowed)
        wire = request(judge(uid,"<answer>",TRACKS[0]),EXTRACT,data)
        rows[uid] = {"wire":wire,"allowed":allowed,
                     "originals":{item["memory_id"]:item["text"] for item in evidence}}
    assert len(rows) == inventory["activation"]["C_open"]
    signature = dict(training=inventory["training_sha256"], service=train["service"], cards=rows,
                     files={n:q.sha((HERE / n).read_bytes()) for n in
                            ("annotate_conditions.py","behavior.py","run_conditions.sh")})
    return signature


def annotate(plan):
    run_stage = support["stage"]
    run_stage.__globals__.update(RUN=NAMESPACE,PRIVATE=PIN.parent,DETAIL=STAGE,FIGURE=TRACKS[1])
    cards = plan["cards"]
    results = run_stage(STAGE,{(u,"worksheet"):r["wire"] for u,r in cards.items()},
                        plan["service"],True)
    private = {}
    counts = Counter()
    admitted = 0
    for (uid,_),res in results.items():
        card = cards[uid]
        decoded = worksheet(res["answer"],card["originals"],set(card["allowed"])) if res["status"]=="OK" else None
        status = res["status"] if res["status"]!="OK" else "INVALID" if decoded is None else "OK"
        counts[status] += 1
        admitted += len(decoded or {})
        private[uid] = dict(status=status,conditions=decoded)
    recs = [q.read(p) for p in NAMESPACE.glob("*/visible/*/record.json")]
    summary = dict(worksheet_plan_sha256=q.sha(plan), status=counts, tasks=len(cards),
                   eligible_positions=sum(len(r["allowed"]) for r in cards.values()),
                   conditions=admitted, empty=sum(x["conditions"]=={} for x in private.values()),
                   physical=len(recs),
                   known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in recs),
                   observer_protocol_sha256=q.sha(OBSERVE))
    return private,summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        summary = dict(tasks=len(plan["cards"]), eligible_positions=sum(len(r["allowed"]) for r in plan["cards"].values()),
                       worksheet_plan_sha256=q.sha(plan), training=plan["training"], requests_at_freeze=0)
        q.probe.freeze(HERE/"CONDITION_INVENTORY.json",summary)
        print(json.dumps(summary,sort_keys=True))
    else:
        if q.read(PIN)!=plan:
            raise ValueError("Condition worksheet roster drift")
        with q.probe.runner_lock(NAMESPACE/"runner.lock"):
            result,summary = annotate(plan)
            if not any(summary["status"].get(s) for s in ("UNISSUED","PENDING_DELIVERY_UNKNOWN")):
                q.probe.freeze(PIN.parent/"SETTLED.json",result)
        (HERE/"CONDITION_READOUT.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
        print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
