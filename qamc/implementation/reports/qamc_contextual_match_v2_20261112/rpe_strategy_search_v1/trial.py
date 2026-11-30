"""Start a score-separated search over complete RPEval generation strategies."""
import argparse
from collections import Counter
import json
from pathlib import Path
from runpy import run_path

from partition import assign
from strategies import make_wire, SEEDS


HERE = Path(__file__).resolve().parent
COVERAGE = HERE.parent / "rpe_figure17_coverage_v1"
coverage = run_path(str(COVERAGE / "trial.py"))
q, support = coverage["q"], coverage["support"]
ACTOR = "StrategyActor"
TRACKS = coverage["DETAIL"], coverage["FIGURE"]
RUN = q.RUNS / HERE.name
PRIVATE = RUN / "private"


def pilot_members(cards, train):
    """Use one training case per observed label-by-activation cell, with distinct groups."""
    strata = sorted({(cards[u]["stratum"], cards[u]["history_open"]) for u in train})
    group = {}
    # Constrained cells get priority, then use a predeclared hash within each cell.
    members = {
        key: sorted((u for u in train if (cards[u]["stratum"], cards[u]["history_open"]) == key),
                    key=lambda u: q.sha(["seed-pilot", u]))
        for key in strata
    }
    picked = {}
    for key in sorted(strata, key=lambda k: (len(members[k]), k)):
        for uid in members[key]:
            g = cards[uid]["group"]
            if g not in group:
                group[g] = uid
                picked[key] = uid
                break
    if len(picked) != len(strata):
        raise ValueError("Unable to construct six disjoint pilot strata")
    return list(picked.values())


def prepare(asset):
    frozen, judge = coverage["prepare"](asset)
    if (q.read(coverage["PRIVATE"] / "PLAN.json") != frozen
            or q.read(COVERAGE / "INVENTORY.json")["plan_sha256"] != q.sha(frozen)):
        raise ValueError("Source coverage manifest drift")
    cases = frozen["cards"]
    split, counts = assign(cases, q.sha)
    pilot = pilot_members(cases, split["train"])
    wires = {(uid, name): make_wire(cases[uid]["wires"]["COMMON"], prompt)
             for uid in pilot for name, prompt in SEEDS.items()}
    assert all(w["messages"][1] == cases[u]["wires"]["COMMON"]["messages"][1] for (u,_),w in wires.items())
    assert {q.sha(w) for w in wires.values()}.isdisjoint(
        q.sha(w) for r in cases.values() for w in r["wires"].values())
    files = ("trial.py", "partition.py", "strategies.py", "run.sh")
    plan = dict(coverage_pin=q.sha(frozen), folders=split, pilot=pilot, seeds=SEEDS,
                pilot_wires=[[uid, name, req] for (uid, name), req in wires.items()],
                files={name:q.sha((HERE / name).read_bytes()) for name in files})
    inventory = dict(source_sha256=q.sha(frozen), split_sha256=q.sha(split),
                     plan_sha256=q.sha(plan), folds=counts,
                     pilot_tasks=len(pilot), seed_names=list(SEEDS),
                     logical_actors=len(wires), unique_actors=len({q.sha(w) for w in wires.values()}),
                     max_judges=2*len(wires), requests_at_freeze=0,
                     independent_confirmation=False)
    return plan, inventory, frozen, judge


def run(plan, frozen, judge):
    namespace = RUN / "Pilot"
    private = namespace / "private"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    dispatch = support["stage"]
    dispatch.__globals__.update(RUN=namespace, PRIVATE=private, DETAIL=ACTOR, FIGURE=TRACKS[1])
    wires = {(uid,name):w for uid,name,w in plan["pilot_wires"]}
    responses = dispatch(ACTOR,wires,frozen["service"],True)
    dispatch.__globals__.update(DETAIL=TRACKS[0])
    answers = {k:r["answer"] for k,r in responses.items() if r["status"] == "OK" and r.get("answer")}
    scores = {k:{} for k in wires}
    actor_unissued = sum(r["status"] == "UNISSUED" for r in responses.values())
    # The score manifest depends on the exact realized answer set. Complete any
    # unissued Actor work before freezing a scoring manifest for the namespace.
    for track in (() if actor_unissued else TRACKS):
        requests = {k:judge(k[0],a,track) for k,a in answers.items()}
        outputs = dispatch(track,requests,frozen["service"],True)
        for (uid,name),reply in outputs.items():
            score = q.links["score"](reply,frozen["cards"][uid]["positions"],track)
            fields = ("status","match","matched","positions","OPB","UPB","FM","severity")
            scores[uid,name][track] = {f:score[f] for f in fields if f in score}
    rows = [dict(task_sha256=q.sha([HERE.name,uid]), strategy=name,
                 stratum=frozen["cards"][uid]["stratum"], history_open=frozen["cards"][uid]["history_open"],
                 positions=frozen["cards"][uid]["positions"], status=responses[uid,name]["status"],
                 scores=scores[uid,name]) for uid,name in wires]
    ledger = [q.read(p) for p in namespace.glob("*/visible/*/record.json")]
    summary = dict(rows=rows, logical_actors=Counter(r["status"] for r in rows),
                   actor_unissued=actor_unissued,
                   physical_calls=len(ledger), stages=Counter(x["unit"]["stage"] for x in ledger),
                   transport=Counter(x["status"] for x in ledger),
                   known_tokens=sum((x.get("usage") or {}).get("total_tokens",0) for x in ledger),
                   unknown_usage=sum((x.get("usage") or {}).get("total_tokens") is None for x in ledger))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","pilot"))
    parser.add_argument("appendix",type=Path)
    args = parser.parse_args()
    plan, inventory, frozen, judge = prepare(args.appendix.read_bytes())
    pin = PRIVATE / "PLAN.json"
    if args.action == "freeze":
        PRIVATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(pin,plan)
        (HERE / "INVENTORY.json").write_text(json.dumps(inventory,sort_keys=True,indent=2)+"\n")
        print(json.dumps(inventory,sort_keys=True))
        return
    if q.read(pin) != plan:
        raise ValueError("Pilot pin drift")
    with q.probe.runner_lock(RUN / "runner.lock"):
        report = run(plan, frozen, judge)
    (HERE / "PILOT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},sort_keys=True))


if __name__ == "__main__":
    main()
