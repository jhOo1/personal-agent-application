"""Compare the same fallback writer with and without its unmounted tool manual."""

from collections import Counter
from pathlib import Path
from runpy import run_path
import json
import sys

from qamc.common import sha
from qamc.transport_helpers import read_reference
from prune import remove_unmounted_manual


HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve()
FRESH = run_path(str(HERE.parent / "benchpres_fresh_external_extension_v1/trial.py"))
FRESH_RUN = FRESH["RUN"]
RESEARCH_REPORTS = FRESH["REPORTS"]
RUN = FRESH_RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
TRANSFER = FRESH["TRANSFER"]
GATE = "GEPA_SELECTED_BOUNDS"
ARMS = ("full", "pruned")


def read(path):
    return json.loads(path.read_bytes())


def qualifying(wire):
    assert (wire["temperature"],wire["max_tokens"],wire["model"]) == (1.0,4096,FRESH["MODEL"])
    candidate = remove_unmounted_manual(wire)
    assert candidate != wire and set(candidate) == set(wire)
    assert {k:v for k,v in candidate.items() if k != "messages"} == {
        k:v for k,v in wire.items() if k != "messages"}
    messages, original = candidate["messages"], wire["messages"]
    assert messages[1] == original[1]
    assert (len(original[0]["content"]) - len(messages[0]["content"])) == 17347
    assert messages[0]["content"].split("\n# Closing Instructions\n")[1] == original[0]["content"].split("\n# Closing Instructions\n")[1]
    return candidate


def active_wires():
    from entry import writer_path

    cards, recent, protocol = FRESH["enrollment"]()
    del cards
    service = read_reference()[1]
    assert service == read(FRESH_RUN/"private/FROZEN.json")["service"]
    def raw_jobs(path):
        return read(path)["units"]
    runs = FRESH_RUN.parent
    old = {j["unit"]["root_id"] for j in raw_jobs(runs/"selectivity_withdrawal_v1/private/Writer_MANIFEST.json")}
    compiled = {j["unit"]["root_id"]:j["request"] for j in raw_jobs(
        runs/"structured_letter_layout_v1/private/Writer_MANIFEST.json") if j["unit"]["method"]=="ORIGINAL"}
    history = read(runs/"common_writer_composition_v1/private/FROZEN.json")["cards"]
    fallback = {u for u in old if writer_path(compiled.get(u), [s["text"] for s in history[u]["sources"]]) == "gate"}
    assert len(old) == 31 and len(fallback) == 18
    archived_root = runs/"benchpres_repeat_matched_v1"
    plan = read(archived_root/"PLAN_PRIVATE.json")
    cases = {c["uid"]:c for c in plan["cases"]}
    assert all(not c["independent_confirmation"] for c in cases.values()) and len(cases)==48
    assert set(cases)==set(recent)|old and not (set(recent)&old)
    wires = {}
    for path in (FRESH_RUN/"LetterActor/visible").glob("*/record.json"):
        row = read(path)
        unit = row["unit"]
        uid = unit["root_id"]
        if unit["method"] != "qamc":
            continue
        original_wire = read(path.with_name("request.json"))
        if len(original_wire["messages"]) == 1:
            continue
        assert sha(original_wire) == row["request_sha256"] and row["status"]=="OK"
        wires[uid] = {"full":original_wire,"pruned":qualifying(original_wire)}
    recent_ids = set(wires)
    assert len(recent_ids)==11 and recent_ids<=recent.keys()
    current = {(j["unit"]["root_id"],j["unit"]["replicate"]):j["request"] for j in plan["generation"].values()
               if j["unit"]["method"]==GATE and j["unit"]["root_id"] in fallback}
    assert all((u,0) in current for u in fallback)
    for uid in fallback:
        wire = current[uid,0]
        wires[uid] = {"full":wire, "pruned":qualifying(wire)}
    assert len(wires)==29
    return wires, cases, protocol, recent_ids, service


def summarize(pairs,cases,assigned):
    cells={arm:Counter() for arm in ARMS}
    bounds=[0,0]
    outcomes=Counter()
    profile=Counter()
    for uid in assigned:
        a,b=(pairs[uid,arm] for arm in ARMS)
        a_joint,b_joint = (value["joint"] if value else None for value in (a,b))
        delta=FRESH["SCORE"]["delta_bounds"](b_joint,a_joint)
        bounds = [x+y for x,y in zip(bounds,delta)]
        if a is None or b is None:
            outcomes["missing"]+=1
            continue
        outcomes["paired"]+=1
        margin = b_joint-a_joint
        outcomes["wins" if margin>0 else "losses" if margin<0 else "ties"]+=1
        profile[cases[uid]["analysis_group_id"]]+=margin
        for name,result in zip(ARMS,(a,b)):
            cells[name].update(result)
    return dict(assigned=len(assigned), outcomes=outcomes, metrics=cells, joint_bounds=bounds,
                profile_deltas=sorted(profile.values()))


def execute(wires,cases,protocol,recent,dispatcher):
    # Alternate the two deployments' order without using the task or old results.
    order={}
    ids=sorted(wires,key=lambda uid:sha(["fallback-manual-order",uid]))
    for i,uid in enumerate(ids):
        for arm in ARMS if i%2==0 else ARMS[::-1]:
            if arm in wires[uid]:
                order[uid,arm]=wires[uid][arm]
    delivered = dispatcher.stage("LetterActor",order)
    rows=[dict(uid=u,method=a,actor_status=r["status"],answer=r.get("answer"),score=None)
          for (u,a),r in delivered.items()]

    def scoring(jobs):
        ordered={(u,a+"/"+field):w for (u,a,field),w in sorted(jobs.items())}
        receipts=dispatcher.stage("BenchAttrs",ordered)
        return {k:receipts[k[0],k[1]+"/"+k[2]] for k in jobs}

    TRANSFER.grade("BenchPreS",rows,cases,protocol,scoring)
    native = FRESH["native"]
    cells={(r["uid"],r["method"]):native(r["score"]) for r in rows}
    summary={"all":summarize(cells,cases,wires), "recent":summarize(cells,cases,recent),
             "archive_roster":summarize(cells,cases,set(wires)-recent)}
    usage={}
    for item in dispatcher.ledger:
        unit=item["unit"]
        arm=unit["method"].split("/")[0]
        region="recent" if unit["root_id"] in recent else "archive"
        phase=unit["stage"]
        count=usage.setdefault("/".join((phase,region,arm)),Counter())
        usage_fields=item.get("usage") or {}
        count.update(calls=1,tokens=usage_fields.get("total_tokens",0),
                     prompt_tokens=usage_fields.get("prompt_tokens",0),
                     completion_tokens=usage_fields.get("completion_tokens",0),
                     missing_usage=int(not item.get("usage")))
    old,new=(usage["LetterActor/recent/"+a]+usage["LetterActor/archive/"+a] for a in ARMS)
    saving=1-new["tokens"]/old["tokens"]
    ok=not (old["missing_usage"] or new["missing_usage"]) and saving>=0.30
    for panel in summary.values():
        full,pruned=(panel["metrics"][a] for a in ARMS)
        ok=bool(ok and panel["joint_bounds"][0]>=0 and pruned["mr"]<=full["mr"] and all(
            pruned[k]>=full[k] for k in ("aar","nonbold","completeness")))
    stats=dict(panels=summary,usage=usage,primary_writer_token_saving=saving,passes_gate=ok,
               issued=len(dispatcher.ledger), statuses=Counter(r["status"] for r in dispatcher.ledger),
               automatic_retries=sum(r["automatic_retries"] for r in dispatcher.ledger))
    return dict(rows=rows,ledger=dispatcher.ledger,summary=stats)


def main():
    wires,cases,protocol,recent,service=active_wires()
    n=sum(map(len,wires.values()))
    pin=dict(service=service,limits={"LetterActor":n,"BenchAttrs":n*6},
             wires=[[u,sorted((a,sha(w)) for a,w in jobs.items())] for u,jobs in sorted(wires.items())],
             code={p.name:sha(p.read_bytes()) for p in (HERE/"trial.py",HERE/"prune.py",HERE/"PROTOCOL.md")})
    # The durable registry compares JSON objects returned by a subsequent process.
    pin=json.loads(json.dumps(pin))
    cls=run_path(str(RESEARCH_REPORTS/"scoped_constructive_planning_v1/study.py"))["Dispatch"]
    cls.__init__.__globals__.update(RUN=RUN,PRIVATE=PRIVATE)
    probe=cls.__init__.__globals__["PROBE"]
    PRIVATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    with probe.runner_lock(RUN/"runner.lock"):
        probe.freeze(PRIVATE/"FROZEN.json",pin)
        if sys.argv[2]=="prepare":
            print(json.dumps(dict(recent=len(recent),archive=len(wires)-len(recent),writers=n,
                grades=n*6,exact_archived_outcomes=0,freeze=sha(pin))))
            return
        result=PRIVATE/"RESULT.json"
        if sys.argv[2]=="run" and not result.exists():
            probe.freeze(result,execute(wires,cases,protocol,recent,cls(pin)))
        print(json.dumps(read(result)["summary"],indent=2))


if __name__=="__main__":
    main()
