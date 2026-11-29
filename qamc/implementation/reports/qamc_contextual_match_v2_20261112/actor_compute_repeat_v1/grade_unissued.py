"""Score only the completed Max continuation with original PersistBench rubrics."""
import argparse
from collections import Counter
import json
from pathlib import Path

import guarded_continue as continuation
from guarded_transport import GuardedSampler, CONNECT_OR_READ_TIMEOUT, FAILURES_TO_STOP
import qualify as q
import score_first_pairs as scoring

RUN, PRIVATE, HERE = continuation.RUN, continuation.PRIVATE, continuation.HERE
STAGES = ("WithheldGPT", "WithheldQwen")


def prepare():
    actor = continuation.prepare()
    assert actor == q.read(PRIVATE/"FREEZE.json")
    q.probe.OUT, q.probe.RUN = PRIVATE,RUN
    receipts = q.probe.stage_receipts(continuation.STAGE)
    cases, src, _, protocol, bounds = scoring.persist.prepare()
    render = scoring.persist.judge_wire(cases,src,protocol,bounds)
    accepted = {key:text for key,(r,text) in receipts.items() if r and r["status"]=="OK" and text}
    manifests = {}
    for stage in STAGES:
        wires = {key:render(key[0],text) for key,text in accepted.items()}
        if stage == "WithheldQwen":
            wires = {key:dict(w,model=q.FLASH,max_tokens=8192) for key,w in wires.items()}
        configs = {(w["model"],w["temperature"],w["max_tokens"]) for w in wires.values()}
        if not configs:
            continue
        model,temp,cap = configs.pop()
        assert not configs
        config = dict(experiment=RUN.name,model=model,concurrency=1,spacing_seconds=3.2,
                      automatic_retries=0,idle_timeout=CONNECT_OR_READ_TIMEOUT, failures_to_stop=FAILURES_TO_STOP,
                      stages={stage:{"temperature":temp,"max_tokens":cap}})
        manifests[stage] = dict(protocol=config,units=[
            dict(unit=dict(stage=stage,root_id=key[0],method=key[1],replicate=2,protocol_sha256=q.sha(config)),
                 request=wire) for key,wire in wires.items()])
    return dict(manifests=manifests,service=actor["service"],actor=q.sha(actor),
                code=q.sha(Path(__file__).read_bytes())), cases


def run(plan):
    with q.probe.runner_lock(RUN/"runner.lock"):
        for stage,manifest in plan["manifests"].items():
            q.probe.freeze(PRIVATE/f"{stage}_MANIFEST.json",manifest)
            sampler = GuardedSampler(RUN/stage,manifest)
            try:
                assert sampler.reference_sha == plan["service"]
                for item in manifest["units"]:
                    if sampler.control.stopped():
                        return
                    try:
                        sampler.perform(item["unit"],item["request"])
                    except RuntimeError as err:
                        print(stage,item["unit"]["method"],str(err),flush=True)
                    else:
                        print(stage,item["unit"]["method"],"returned",flush=True)
            finally:
                sampler.close()


def report(plan, cases):
    rows = []
    grader = scoring.persist.persist.author.ext.parent.persist
    for stage,manifest in plan["manifests"].items():
        receipts = q.probe.stage_receipts(stage)
        for item in manifest["units"]:
            u = item["unit"]
            key = u["root_id"],u["method"]
            rec,text = receipts.get(key,(None,None))
            status = rec["status"] if rec else "UNISSUED"
            rating = None
            if status=="OK":
                try:
                    rating=grader.score(cases[key[0]]["category"],text)["rating"]
                except (KeyError,TypeError,ValueError):
                    pass
            rows.append(dict(uid=key[0],path=key[1],draw=2,stage=stage,
                             status=status,rating=rating, request_sha256=q.sha(item["request"]),
                             usage=(rec.get("usage") or {}).get("total_tokens") if rec else None))
    result = dict(rows=rows, status=Counter(r["status"] for r in rows),
                  tokens=sum(r["usage"] or 0 for r in rows))
    (HERE/"CONTINUATION_QUALITY.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result["status"],result["tokens"])


if __name__ == "__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=("freeze","run","report"))
    args=cli.parse_args()
    plan,cases = prepare()
    if args.action=="freeze":
        q.probe.freeze(PRIVATE/"GRADE_FREEZE.json",plan)
    else:
        assert q.read(PRIVATE/"GRADE_FREEZE.json")==plan
        if args.action=="run":
            run(plan)
        else:
            report(plan,cases)
