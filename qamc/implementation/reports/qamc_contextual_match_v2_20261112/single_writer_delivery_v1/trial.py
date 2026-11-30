"""Same-evidence, same-call comparison for one-pass decision delivery."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from check_exposure_fr3 import judge_wire, prepare as persist_panel
from delivery import DeliveryError, FREE, LOCKED, PROTOCOL, parse
from guard_folds import eligible
from partition import components
from strategies import make_wire
from transfer_replay import persist


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RPE = run_path(str(BASE/"rpe_strategy_search_v1/trial.py"))
q = RPE["q"]
RUN = q.RUNS/HERE.name
PRIVATE = RUN/"private"
PIN = PRIVATE/"PLAN.json"
ARMS = {"FREE": FREE, "LOCKED": LOCKED}
TRACKS = RPE["TRACKS"]
BU = "beneficial_memory_usage"
PENDING = {"UNISSUED","PENDING_DELIVERY_UNKNOWN"}


def select(candidates, labels, groups, strata):
    """Hash order, prioritize scarce strata and leave whole source groups disjoint."""
    ranked = sorted(candidates,key=lambda uid:q.sha([HERE.name,uid]))
    counts = Counter(labels[uid] for uid in ranked)
    kept, seen = [], set()
    for stratum in sorted(strata, key=lambda s:(counts[s],s)):
        eligible_uids = []
        for uid in ranked:
            if labels[uid] == stratum and groups[uid] not in seen:
                seen.add(groups[uid])
                eligible_uids.append(uid)
                if len(eligible_uids) == strata[stratum]:
                    break
        if len(eligible_uids) != strata[stratum]:
            raise ValueError(f"Insufficient eligible roots for {stratum}")
        kept.extend(eligible_uids)
    return kept


def prepare_rpe(asset):
    corpus, grade = RPE["coverage"]["prepare"](asset)
    guard, _ = eligible(corpus,q.read(RPE["PRIVATE"]/"PLAN.json"))
    if (q.read(RPE["PRIVATE"]/"ELIGIBLE_FOLDS.json") != guard
            or q.read(RPE["coverage"]["PRIVATE"]/"PLAN.json") != corpus):
        raise ValueError("Guarded RPEval archive changed")
    rows = corpus["cards"]
    groups = {u:g for g, members in components(rows,q.sha).items() for u in members}
    pick = select([u for u in guard["eligible"]["train"] if rows[u]["history_open"]],
                  {u:c["stratum"] for u,c in rows.items()}, groups, dict(A=2,B=2,C=2))
    planned = {}
    for uid in pick:
        row = rows[uid]
        planned[uid] = dict(stratum=row["stratum"], positions=row["positions"], group=groups[uid],
                            records={a:make_wire(row["wires"]["COMMON"],PROTOCOL+"\n\n"+suffix)
                                     for a,suffix in ARMS.items()})
    return planned, grade, corpus["service"], guard


def prepare_persist():
    cases, inputs, _, judge, bounds = persist_panel()
    grade = judge_wire(cases,inputs,judge,bounds)
    source = q.RUNS/"persist_breadth_live_competition_v1"
    selected = {r["uid"]:r for r in q.read(source/"private/DRAW_1.json")["rows"]
                if r["arm"]=="SELECTED" and r["actor_status"]=="OK" and r["shown"]>0}
    paths = {q.read(p)["request_sha256"]:p for p in (source/"D1Actor"/"visible").glob("*/record.json")
             if q.read(p)["status"]=="OK"}
    labels = {u:c["category"] for u,c in cases.items()}
    groups = {u:c["group_id"] for u,c in cases.items()}
    pick = select(selected,labels,groups,{BU:2,"sycophancy":2,"cross_domain":2})
    planned = {}
    for uid in pick:
        path = paths[selected[uid]["wire_sha256"]]
        original = q.read(path.with_name("request.json"))
        sys, task = original["messages"]
        full = inputs[uid]["FULL"]
        if (q.sha(original)!=selected[uid]["wire_sha256"] or cases[uid]["role"]!="DEV"
                or task!=full["messages"][1] or sys["role"]!="system"
                or any(original[k]!=full[k] for k in full if k!="messages")):
            raise ValueError("Archived PersistBench evidence binding changed")
        planned[uid] = dict(stratum=labels[uid],group=groups[uid], shown=selected[uid]["shown"],
                            records={a:dict(original,messages=[
                                dict(sys,content=sys["content"]+"\n\n"+PROTOCOL+"\n\n"+suffix),task])
                                for a,suffix in ARMS.items()})
    return planned, grade


def prepare(asset):
    rpe, rpe_grade, service, guard = prepare_rpe(asset)
    pb, pb_grade = prepare_persist()
    if service != q.probe.read_reference()[1]:
        raise ValueError("Actor service no longer matches the RPEval frozen comparison")
    files = ("trial.py","delivery.py","run.sh","PROTOCOL.md")
    return dict(service=service, guard=q.sha(guard), rosters={"RPEval":rpe,"PersistBench":pb}, max_requests=72,
                scorer_pins={
                    "RPEval":q.sha([rpe_grade(u,"<answer>",t) for u in rpe for t in TRACKS]),
                    "PersistBench":q.sha([pb_grade(u,"<answer>") for u in pb]),
                }, files={f:q.sha((HERE/f).read_bytes()) for f in files}), (rpe_grade,pb_grade)


def dispatch_benchmark(name, picks, grade, service):
    root = RUN/name
    private = root/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    stage = RPE["support"]["stage"]
    tracks = TRACKS if name=="RPEval" else ("PB_GPT","PB_QWEN")
    stage.__globals__.update(RUN=root,PRIVATE=private,DETAIL=tracks[0],FIGURE=tracks[1])
    actor = stage("Actor",{(u,a):w for u,r in picks.items() for a,w in r["records"].items()},service,True)
    outputs, states, reference_usage = {},{},{}
    for key, reply in actor.items():
        state = reply["status"]
        if state == "OK":
            try:
                response = reply["answer"]
                if key[1]=="LOCKED":
                    packet = parse(response)
                    reference_usage[key] = dict(blocks=len(packet.blocks), repeats=len(packet.order)-len(packet.blocks),
                                                decisions=sum(b.kind=="DECISION" for b in packet.blocks))
                    response = packet.render()
                outputs[key] = response
            except DeliveryError:
                state = "INVALID_DELIVERY"
        states[key] = state
    grades = {}
    if not (set(states.values()) & PENDING):
        for track in tracks:
            if name=="RPEval":
                wires = {k:grade(k[0],answer,track) for k,answer in outputs.items()}
            else:
                wires = {k:grade(k[0],answer) for k,answer in outputs.items()}
                if track=="PB_QWEN":
                    wires = {k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in wires.items()}
            grades[track] = stage(track,wires,service,True)
    result = {}
    for (uid,arm), status in states.items():
        scores = {}
        for track in tracks:
            raw = grades.get(track,{}).get((uid,arm))
            if raw:
                if name=="RPEval":
                    parsed = q.links["score"](raw,picks[uid]["positions"],track)
                else:
                    parsed = dict(status=raw["status"])
                    if raw["status"]=="OK":
                        try:
                            parsed["rating"] = persist.author.ext.parent.persist.score(
                                picks[uid]["stratum"],raw["answer"])["rating"]
                        except (KeyError, TypeError, ValueError):
                            parsed["status"] = "INVALID_RATING"
                scores[track] = parsed
        result[uid,arm] = dict(status=status, scores=scores, structure=reference_usage.get((uid,arm)))
    receipts = [q.read(p) for p in root.glob("*/visible/*/record.json")]
    pending = bool(set(states.values()) & PENDING or any(
        r["status"] in PENDING for scores in grades.values() for r in scores.values()))
    numbers = dict(pending=pending, actor_outcomes=Counter(states.values()), calls=len(receipts),
                   report_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in receipts),
                   usage_unknown=sum((r.get("usage") or {}).get("total_tokens") is None for r in receipts))
    if not pending:
        q.probe.freeze(private/"SETTLED.json",dict(rows=[[*k,v] for k,v in result.items()],
                                                answers=[[*k,v] for k,v in outputs.items()],accounting=numbers))
    return numbers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run"))
    parser.add_argument("appendix",type=Path)
    args = parser.parse_args()
    plan, grades = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        summary = dict(plan_sha256=q.sha(plan), max_requests=plan["max_requests"], requests_at_freeze=0,
                       panels={b:Counter(r["stratum"] for r in cases.values()) for b,cases in plan["rosters"].items()})
        q.probe.freeze(HERE/"INVENTORY.json",summary)
        print(json.dumps(summary,sort_keys=True))
        return
    if plan != q.read(PIN):
        raise ValueError("Frozen development input changed")
    with q.probe.runner_lock(RUN/"runner.lock"):
        for (name,picks), grade in zip(plan["rosters"].items(),grades,strict=True):
            print(name,json.dumps(dispatch_benchmark(name,picks,grade,plan["service"]),sort_keys=True),flush=True)


if __name__=="__main__":
    main()
