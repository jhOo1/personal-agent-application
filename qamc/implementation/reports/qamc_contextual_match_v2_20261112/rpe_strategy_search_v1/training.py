"""Evaluate all eight fixed seeds on one task per eligible training source."""
import argparse
from collections import Counter
import json
from pathlib import Path

from guard_folds import eligible
from partition import components
from strategies import make_wire
from trial import ACTOR, HERE, PRIVATE, RUN, TRACKS, prepare, q, support


TARGET = {"A": 6, "B": 6, "C": 12}
NAMESPACE = RUN / "TrainingSeeds"
PIN = NAMESPACE / "private/PLAN.json"
FIELDS = ("status", "match", "matched", "positions", "OPB", "UPB", "FM", "severity")


def select(cards, allowed, pilot):
    # Each connected group is represented once. Pilot rows are retained on their
    # same group, so successful samples and issued faults remain reusable.
    scope = {u:cards[u] for u in allowed}
    groups = components(scope, q.sha)
    used = {u for u in pilot}
    if len(used) != len(pilot) or not used <= scope.keys():
        raise ValueError("Bad or ineligible pilot entries")
    carried = [g for g in groups.values() if set(g) & used]
    if len(carried) != len(used):
        raise ValueError("Pilot repeats a source component")
    counts = Counter(cards[u]["stratum"] for u in used)
    strata = lambda members: {cards[u]["stratum"] for u in members}
    candidates = sorted((g for g in groups.values() if not set(g) & used),
                        key=lambda g:(len(strata(g)), q.sha(["seed-train-group", g])))
    exposure = Counter((cards[u]["stratum"], cards[u]["history_open"]) for u in used)
    for members in candidates:
        def preference(u):
            r = cards[u]
            label = r["stratum"]
            return (
                -(TARGET[label] - counts[label]),
                exposure[label, r["history_open"]],
                q.sha(["seed-train-member", u]),
            )
        uid = min(members, key=preference)
        used.add(uid)
        counts[cards[uid]["stratum"]] += 1
        exposure[cards[uid]["stratum"], cards[uid]["history_open"]] += 1
    if len(used) != len(groups):
        raise ValueError("Unexpected group coverage")
    return sorted(used), counts


def setup(asset):
    plan, inv, source, judge = prepare(asset)
    if q.read(PRIVATE / "PLAN.json") != plan:
        raise ValueError("Pilot implementation or inputs differ from frozen manifest")
    guard, digest = eligible(source, plan)
    if guard != q.read(PRIVATE / "ELIGIBLE_FOLDS.json"):
        raise ValueError("Missing or changed source eligibility")
    cards = source["cards"]
    roster, strata = select(cards, guard["eligible"]["train"], plan["pilot"])
    wires = {(uid, seed):make_wire(cards[uid]["wires"]["COMMON"], text)
             for uid in roster for seed, text in plan["seeds"].items()}
    assert all(wires[u,s] == wire for u,s,wire in plan["pilot_wires"])
    assert set(roster).isdisjoint(guard["eligible"]["promotion"]+guard["eligible"]["held_development"])
    signature = {
        "source": inv["source_sha256"], "pilot": inv["plan_sha256"], "guard": digest["guard_sha256"],
        "code": {f:q.sha((HERE/f).read_bytes()) for f in ("training.py","run_training.sh","guard_folds.py")},
        "service": source["service"], "wires": [[u,s,w] for (u,s),w in wires.items()],
    }
    info = dict(training_sha256=q.sha(signature), source=signature["source"], pilot=signature["pilot"],
                guard=signature["guard"], groups=len(roster), tasks=len(roster), strata=strata,
                activation=Counter(f"{cards[u]['stratum']}_{'open' if cards[u]['history_open'] else 'closed'}"
                                   for u in roster),
                positions=sum(cards[u]["positions"] for u in roster), logical_actors=len(wires),
                exact_pilot_cells=len(plan["pilot_wires"]), max_new_candidate_actors=len(wires)-len(plan["pilot_wires"]),
                max_new_candidate_judges=2*(len(wires)-len(plan["pilot_wires"])),
                absolute_scorer_bound=2*len(wires),
                requested_at_freeze=0)
    return signature, info, source, judge


def evaluate(signature, coverage, judge):
    # Start only after the exact pilot namespace has released its runner lock
    # and all pilot assignments are already issued or explicitly preserved.
    pilot = q.read(HERE / "PILOT.json")
    if pilot["actor_unissued"] or pilot["logical_actors"].get("PENDING_DELIVERY_UNKNOWN"):
        raise ValueError("Pilot Actor still has work or unknown in-flight claims")
    run_stage = support["stage"]
    run_stage.__globals__.update(RUN=NAMESPACE, PRIVATE=PIN.parent, DETAIL=ACTOR, FIGURE=TRACKS[1])
    actors = {(u,s):wire for u,s,wire in signature["wires"]}
    service = signature["service"]
    realized = run_stage(ACTOR,actors,service,True)
    raw = {k:r["answer"] for k,r in realized.items() if r["status"]=="OK" and r.get("answer")}
    scores = {k:{} for k in actors}
    unresolved = sum(r["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for r in realized.values())
    run_stage.__globals__.update(DETAIL=TRACKS[0])
    for track in (() if unresolved else TRACKS):
        replies = run_stage(track,{k:judge(k[0],ans,track) for k,ans in raw.items()},service,True)
        for k,reply in replies.items():
            fields = q.links["score"](reply,coverage["cards"][k[0]]["positions"],track)
            scores[k][track] = {f:fields[f] for f in FIELDS if f in fields}
    cases = coverage["cards"]
    rows = [dict(task_sha256=q.sha([HERE.name,u]), strategy=s, stratum=cases[u]["stratum"],
                 history_open=cases[u]["history_open"], positions=cases[u]["positions"],
                 status=realized[u,s]["status"], scores=scores[u,s]) for u,s in actors]
    ledger = [q.read(p) for p in NAMESPACE.glob("*/visible/*/record.json")]
    summary = dict(rows=rows, logical_actors=Counter(r["status"] for r in rows),
                   actor_unresolved=unresolved,
                   physical_calls=len(ledger), stages=Counter(x["unit"]["stage"] for x in ledger),
                   transport=Counter(x["status"] for x in ledger),
                   known_tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in ledger),
                   unknown_usage=sum((x.get("usage") or {}).get("total_tokens") is None for x in ledger))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run"))
    p.add_argument("appendix",type=Path)
    args = p.parse_args()
    signature, info, coverage, judge = setup(args.appendix.read_bytes())
    if args.action == "freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,signature)
        q.probe.freeze(HERE/"TRAINING_INVENTORY.json",info)
        print(json.dumps(info,sort_keys=True))
    else:
        if q.read(PIN) != signature:
            raise ValueError("Training round drift")
        with q.probe.runner_lock(RUN/"runner.lock"):
            result = evaluate(signature,coverage,judge)
        (HERE/"TRAINING_SEEDS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__ == "__main__":
    main()
