"""Settle the RPEval slice from existing receipts while PersistBench is still running."""
import argparse
import json
from pathlib import Path
from runpy import run_path

from run_role_grounded import ARMS, PRIVATE, Q, RPE_TRACKS, RUN, STAGE, UNSETTLED, prep


rpe_result = run_path(str(Path(__file__).with_name("summarize.py")))["rpe_result"]


def replay(plan, grade):
    cards = {uid: row for uid, row in plan["cards"].items() if row["benchmark"] == "rpe"}
    binding = Q.read(PRIVATE/"BindingOutcome.json")
    STAGE.__globals__.update(RUN=RUN,PRIVATE=PRIVATE,DETAIL=RPE_TRACKS[0],FIGURE=RPE_TRACKS[1])
    actor_jobs = {(uid, arm): binding[uid]["wires"][arm] for uid in cards for arm in ARMS
                  if binding[uid]["bind_status"] != "FAILED_DELIVERY_UNKNOWN"}
    actors = STAGE("rpeActor1", actor_jobs, plan["service"], False)
    if any(r["status"] in UNSETTLED for r in actors.values()):
        return None
    rows = {(uid, arm, 1): {"scores": {}} for uid in cards for arm in ARMS}
    for track in RPE_TRACKS:
        jobs = {key: grade(key[0], reply["answer"], track) for key, reply in actors.items()
                if reply["status"] == "OK" and reply.get("answer")}
        replies = STAGE(track, jobs, plan["service"], False)
        if any(r["status"] in UNSETTLED for r in replies.values()):
            return None
        for uid, arm, _ in rows:
            result = replies.get((uid,arm))
            rows[uid, arm, 1]["scores"][track] = (Q.links["score"](result, cards[uid]["positions"], track)
                                                 if result else {"status":"NO_ANSWER"})
    return dict(plan_sha256=Q.sha(plan), cloud_requests=0, rpe=rpe_result(rows,cards)), rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("appendix", type=Path)
    args = p.parse_args()
    plan, _, grader, _ = prep(args.appendix.read_bytes())
    if plan != Q.read(PRIVATE/"PLAN.json"):
        raise ValueError("Cannot replay a different frozen comparison")
    outcome = replay(plan, grader)
    if outcome is None:
        print(json.dumps({"settled": False, "cloud_requests": 0}))
    else:
        totals, rows = outcome
        Q.probe.freeze(PRIVATE/"RPE_REPLAY_ROWS.json", [[*k,v] for k,v in rows.items()])
        print(json.dumps(totals, indent=2, sort_keys=True))
