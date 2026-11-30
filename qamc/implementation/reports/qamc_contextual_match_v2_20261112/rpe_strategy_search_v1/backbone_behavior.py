"""Blindly compare Flash and Max behavior on the same frozen conditions."""
import argparse
import json
from pathlib import Path

from annotate_conditions import PIN as SHEET_PIN
from audit_conditions import strict_scope
from backbone import METHOD, NAMESPACE as BACKBONE, PIN as BACKBONE_PIN, prepare
from behavior import OBSERVE, request
from observe_conditions import AUDITED_WORKSHEETS, observe
from partition import task_input
from trial import ACTOR, HERE, RUN, TRACKS, coverage, q, support


NAMESPACE = RUN/"BackboneObservation"
PIN = NAMESPACE/"private/PLAN.json"


def setup(asset):
    base,source,controls,judge = prepare(asset)
    if q.read(BACKBONE_PIN)!=base:
        raise ValueError("Backbone panel drift")
    report = q.read(HERE/"BACKBONE_RESULTS.json")
    if report["plan_sha256"]!=q.sha(base) or report["actors_unresolved"]:
        raise ValueError("Backbone answers not settled")
    sheets = q.read(SHEET_PIN.parent/"SETTLED.json")
    omitted = strict_scope(sheets,AUDITED_WORKSHEETS)
    jobs = {(u,s):w for u,s,w in base["requests"] if u in sheets}
    read_stage = support["stage"]
    read_stage.__globals__.update(RUN=BACKBONE,PRIVATE=BACKBONE_PIN.parent,DETAIL=ACTOR,FIGURE=TRACKS[1])
    archive = read_stage(ACTOR,jobs,base["service"],False)
    max_digests = {r["uid"]:r["answer_sha256"] for r in report["rows"]}
    flash = {}
    for wave in {source["cards"][u]["wave"] for u in sheets}:
        state = q.read(coverage["RUN"]/f"Wave{wave}"/"private/SETTLED.json")
        flash.update({u:a for u,s,a in state["answers"] if u in sheets and s=="FIGURE17"})
    cards, assignments = {}, []
    for uid,sheet in sheets.items():
        conditions = sheet["conditions"] or {}
        cards[uid] = {"status":sheet["status"],"conditions":conditions,
                      "audited_subset":[m for m in conditions if (uid,m) not in omitted]}
        task = task_input(source["cards"][uid])
        del task["source_evidence"],task["preference_use_policy"]
        template = judge(uid,"<answer>",TRACKS[0])
        methods = {
            "FIGURE17":(flash.get(uid),controls[uid]["methods"]["FIGURE17"]["answer_sha256"]),
            METHOD:(archive[uid,METHOD].get("answer"),max_digests[uid]),
        }
        for name,(ans,digest) in methods.items():
            if (q.sha(ans) if ans else None)!=digest:
                raise ValueError("Saved backbone answer changed")
            if conditions:
                data = dict(task=task,conditions=list(conditions.values()),answer=ans)
                wire = request(template,OBSERVE,data) if ans else None
                assignments.append([uid,name,{"wire":wire,"answer":ans}])
    return dict(service=base["service"],cards=cards,assignments=assignments,backbone=q.sha(base),
                implementation={f:q.sha((HERE/f).read_bytes()) for f in
                                ("backbone_behavior.py","observe_conditions.py","behavior.py","run_backbone_behavior.sh")})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan = setup(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        print(json.dumps(dict(plan=q.sha(plan),tasks=len(plan["cards"]),
                             logical_observations=len(plan["assignments"]),requested_at_freeze=0)))
        return
    if q.read(PIN)!=plan:
        raise ValueError("Backbone observation changed")
    with q.probe.runner_lock(NAMESPACE/"runner.lock"):
        traces,summary = observe(plan,NAMESPACE)
        if not any(r["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for r in summary["rows"]):
            q.probe.freeze(PIN.parent/"SETTLED.json",traces)
    (HERE/"BACKBONE_BEHAVIOR.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in summary.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
