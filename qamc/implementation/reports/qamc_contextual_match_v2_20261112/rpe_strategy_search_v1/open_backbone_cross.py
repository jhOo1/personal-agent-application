"""Cross two full-generation contracts with a qualified second model on open history."""
import argparse
from collections import Counter
import json
from pathlib import Path

from evaluate_actors import evaluate
from guard_folds import eligible
from partition import components
from summarize_pilot import TRACKS, compare, key, match
from trial import COVERAGE, HERE, PRIVATE, RUN, coverage, q


ROOT = RUN/"OpenBackboneCross"
PIN = ROOT/"private/PLAN.json"
BACKBONE = "gpt-4.1"
CONTRACTS = ("COMMON","FIGURE17")
PENDING = {"UNISSUED","PENDING_DELIVERY_UNKNOWN"}


def prepare(asset):
    source, grade = coverage["prepare"](asset)
    guard, _ = eligible(source,q.read(PRIVATE/"PLAN.json"))
    if guard!=q.read(PRIVATE/"ELIGIBLE_FOLDS.json") or source!=q.read(coverage["PRIVATE"]/"PLAN.json"):
        raise ValueError("Original development or eligible fold inventory changed")
    if source["service"]!=q.probe.read_reference()[1]:
        raise ValueError("The current benchmark service differs from the comparison service")
    cards = source["cards"]
    references = {}
    for wave in (1,2,3):
        for row in q.read(COVERAGE/f"WAVE{wave}.json")["rows"]:
            uid = row["uid"]
            if uid in references:
                raise ValueError("Task repeated across archive waves")
            references[uid] = row
    graph = components(cards,q.sha)
    training = set(guard["eligible"]["train"])
    candidates = {}
    for group,uids in graph.items():
        kept = [u for u in uids if (u in training and cards[u]["history_open"]
                and all(match(references[u]["methods"][method]["scores"],cards[u]["positions"],track) is not None
                        for track in TRACKS for method in CONTRACTS))]
        if kept:
            candidates[group] = min(kept,key=lambda u:q.sha([ROOT.name,u]))
    if not candidates or len(candidates)>len(training):
        raise ValueError("No complete open-history control in the allowed groups")
    tasks = sorted(candidates.values())
    requests = []
    for uid in tasks:
        for contract in CONTRACTS:
            original = cards[uid]["wires"][contract]
            if original["model"]!="qwen3.8-flash":
                raise ValueError("The saved control is not the fixed Flash request")
            requests.append([uid,contract,dict(original,model=BACKBONE)])
    refs = {key(u):references[u] for u in tasks}
    files = ("open_backbone_cross.py","run_open_backbone_cross.sh","OPEN_BACKBONE_CROSS.md","evaluate_actors.py")
    plan = dict(coverage=q.sha(source),service=source["service"],eligible=q.sha(guard),
                references=q.sha(refs), requests=requests,pairs=len(tasks),max_physical=3*len(requests),
                implementation={name:q.sha((HERE/name).read_bytes()) for name in files})
    return plan,cards,grade,refs


def summarize(result, refs):
    outcomes = {(key(r["uid"]),r["strategy"]):dict(r,task_sha256=key(r["uid"])) for r in result["rows"]}
    if len(outcomes)!=len(refs)*len(CONTRACTS):
        raise ValueError("Candidate outcome does not match the jointly registered roster")
    diagnostics = {
        c:{track:compare([outcomes[h,c] for h in refs],refs,track,c) for track in TRACKS}
        for c in CONTRACTS
    }
    strict = [h for h,ref in refs.items() if all(
        match(outcomes[h,c]["scores"],ref["positions"],t) is not None for t in TRACKS for c in CONTRACTS)]
    joint = {}
    for track in TRACKS:
        methods = {}
        for c in CONTRACTS:
            pairs = [(match(refs[h]["methods"][c]["scores"],refs[h]["positions"],track),
                      match(outcomes[h,c]["scores"],refs[h]["positions"],track),
                      refs[h]["positions"]) for h in strict]
            methods[c] = dict(flash_match=sum(a for a,_,_ in pairs),gpt_match=sum(b for _,b,_ in pairs),
                              flash_exact=sum(a==n for a,_,n in pairs),gpt_exact=sum(b==n for _,b,n in pairs),
                              gpt_wins=sum(b>a for a,b,_ in pairs),gpt_losses=sum(b<a for a,b,_ in pairs))
        joint[track] = methods
    interactions = {}
    for t,cells in joint.items():
        interactions[t] = ((cells["FIGURE17"]["gpt_match"]-cells["COMMON"]["gpt_match"])
                           -(cells["FIGURE17"]["flash_match"]-cells["COMMON"]["flash_match"]))
    return dict(assigned=len(refs), strict_cases=len(strict),strict_positions=sum(refs[h]["positions"] for h in strict),
                strict_scores=joint, paired=diagnostics, contract_by_model_interaction=interactions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","run"))
    parser.add_argument("appendix",type=Path)
    args = parser.parse_args()
    plan,cards,judge,refs=prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        summary=dict(plan_sha256=q.sha(plan),groups=len(refs),max_requests=plan["max_physical"],
                     strata=Counter(r["stratum"] for r in refs.values()),positions=sum(r["positions"] for r in refs.values()),
                     requests_at_freeze=0)
        q.probe.freeze(HERE/"OPEN_BACKBONE_INVENTORY.json",summary)
        print(json.dumps(summary,sort_keys=True))
        return
    if q.read(PIN)!=plan:
        raise ValueError("The crossed model plan changed")
    with q.probe.runner_lock(ROOT/"runner.lock"):
        report,answers=evaluate(ROOT,{(u,c):w for u,c,w in plan["requests"]},plan["service"],cards,judge)
        if report["actors_unresolved"] or any(s["status"] in PENDING
                 for r in report["rows"] for s in r["scores"].values()):
            print(json.dumps(dict(pending=True,actor_unresolved=report["actors_unresolved"],calls=report["physical"])))
            return
        totals=dict(plan_sha256=q.sha(plan), **summarize(report,refs),
                    execution={k:v for k,v in report.items() if k!="rows"})
        q.probe.freeze(PIN.parent/"SETTLED.json",dict(score_rows=report["rows"],report=totals,
                                                   answers=[[*k,a] for k,a in answers.items()]))
        q.probe.freeze(HERE/"OPEN_BACKBONE_RESULTS.json",totals)
        print(json.dumps(totals,sort_keys=True))


if __name__=="__main__":
    main()
