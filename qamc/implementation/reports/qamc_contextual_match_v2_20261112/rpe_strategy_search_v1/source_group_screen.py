"""Select an open-history strategy on one development fold and test it on another."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from evaluate_actors import evaluate
from guard_folds import eligible
from optimize import PIN as EVOLUTION, controls
from partition import components
from policy_visibility import optional_wires
from strategies import make_wire
from summarize_pilot import compare, key, match
from trial import COVERAGE, HERE, PRIVATE, RUN, TRACKS, coverage, q


ROOT = RUN/"SourceGroupScreen"
PIN = ROOT/"private/PLAN.json"
OPEN_METHODS = ("OPTIONAL_RAW", "OPTIONAL_POLICY")
PENDING = {"UNISSUED", "PENDING_DELIVERY_UNKNOWN"}


def prepare(asset):
    corpus, judge = coverage["prepare"](asset)
    source_groups = {u:g for g, members in components(corpus["cards"], q.sha).items() for u in members}
    guard, public_guard = eligible(corpus, q.read(PRIVATE/"PLAN.json"))
    if (q.read(PRIVATE/"ELIGIBLE_FOLDS.json") != guard or q.read(HERE/"ELIGIBLE_FOLDS.json") != public_guard
            or q.read(coverage["PRIVATE"]/"PLAN.json") != corpus):
        raise ValueError("Guarded coverage changed")
    folds = {fold:uids for fold,uids in guard["eligible"].items() if fold != "train"}
    if set(source_groups[u] for u in folds["promotion"]) & set(source_groups[u] for u in folds["held_development"]):
        raise ValueError("Source collision between selection and held development")
    packets = {}
    for fold, uids in folds.items():
        for uid in uids:
            card = corpus["cards"][uid]
            if card["history_open"]:
                packets[uid] = optional_wires(card)
    files = ("source_group_screen.py","run_source_group_screen.sh","SOURCE_GROUP_SCREEN.md",
             "evaluate_actors.py","policy_visibility.py","summarize_pilot.py")
    return dict(corpus=q.sha(corpus), guard=public_guard["guard_sha256"], service=corpus["service"],
                folds=folds, groups=source_groups, optional_wires=packets,
                files={f:q.sha((HERE/f).read_bytes()) for f in files}), corpus, judge


def reference(uids):
    return {u:{"methods":{"FIGURE17":row}} for u,row in controls(uids).items()}


def paired(rows, baseline, groups):
    panel = defaultdict(list)
    for row in rows:
        panel[row["strategy"]].append(dict(row, task_sha256=key(row["uid"])))
    by_method = {}
    for method, items in panel.items():
        severity = Counter()
        severity_paired = 0
        group_delta = defaultdict(Counter)
        summary = {}
        for track in TRACKS:
            stats = compare(items, baseline, track, "FIGURE17")
            summary[track] = stats
            for row in items:
                n = row["positions"]
                b = baseline[row["task_sha256"]]["methods"]["FIGURE17"]
                a, c = match(row["scores"], n, track), match(b["scores"], n, track)
                if a is not None and c is not None:
                    group_delta[groups[row["uid"]]][track] += a - c
                    if track == TRACKS[0]:
                        left, right = row["scores"][track], b["scores"][track]
                        if all(type(x.get(f)) is int for x in (left, right) for f in ("OPB","UPB","FM")):
                            severity_paired += 1
                            for field in ("OPB","UPB","FM"):
                                severity[field] += left[field]-right[field]
        pos = sum(all(x[t] >= 0 for t in TRACKS) and any(x[t] > 0 for t in TRACKS)
                  for x in group_delta.values() if all(t in x for t in TRACKS))
        neg = sum(any(x[t] < 0 for t in TRACKS)
                  for x in group_delta.values() if all(t in x for t in TRACKS))
        delta = [summary[t]["strategy"]-summary[t]["control"] for t in TRACKS]
        lowers = [summary[t]["allocated_delta_bounds"][0] for t in TRACKS]
        by_method[method] = dict(scores=summary, positive_groups=pos, adverse_groups=neg, delta=delta,
                                 min_lower=min(lowers), net_groups=pos-neg,
                                 severity_pairs=severity_paired,
                                 severity_delta={f:severity[f] for f in ("OPB","UPB","FM")},
                                 strata={label:{t:compare([r for r in items if r["stratum"] == label],
                                                          baseline,t,"FIGURE17") for t in TRACKS}
                                         for label in "ABC"})
    return by_method


def ordered(candidates):
    return sorted(candidates,key=lambda name:(
        -min(candidates[name]["delta"]), -candidates[name]["net_groups"],
        -sum(candidates[name]["delta"]), -candidates[name]["min_lower"], name))


def training_challenger(groups):
    result = q.read(HERE/"OPTIMIZER_RESULTS.json")
    if (result["actors_unresolved"] or any(g["status"] in PENDING for r in result["rows"]
                                           for g in r["scores"].values())):
        raise ValueError("Wait for terminal train-only evolution measurements")
    plan = q.read(EVOLUTION)
    if result["plan_sha256"] != q.sha(plan):
        raise ValueError("Train-only evolution report drift")
    report = paired(result["rows"], reference(plan["active_uids"]), groups)
    names = [m for m,r in report.items() if min(r["delta"]) >= 0 and r["positive_groups"] >= 2
             and r["net_groups"] > 0]
    chosen = next(iter(ordered({m:report[m] for m in names})),None)
    prompt = None
    if chosen:
        proposals = q.read(EVOLUTION.parent/"PROPOSALS.json")
        prompt, = [r["instruction"] for r in proposals if chosen == r["arm"]+"/"+r["slot"]
                   and r["status"] in ("OK","UNCHANGED_SEED")]
    return dict(name=chosen, instruction=prompt, train_result_sha256=q.sha(result), comparisons=report)


def promotion_decision(pairs):
    eligible = {m:r for m,r in pairs.items() if m != "OPTIONAL_POLICY" and min(r["delta"]) >= 0
                and r["positive_groups"] >= 2 and r["net_groups"] > 0 and r["min_lower"] >= 0
                and r["severity_pairs"] == r["scores"][TRACKS[0]]["common"]
                and all(v <= 0 for v in r["severity_delta"].values())}
    return next(iter(ordered(eligible)), "FIGURE17")


def run(fold, plan, corpus, judge):
    path = PIN.parent/"CANDIDATE.json"
    if fold == "promotion":
        q.probe.freeze(path, training_challenger(plan["groups"]))
    candidate = q.read(path)
    selected = None
    if fold == "held_development":
        decision = q.read(PIN.parent/"PROMOTION_DECISION.json")
        if decision["candidate_sha256"] != q.sha(candidate) or decision["plan_sha256"] != q.sha(plan):
            raise ValueError("Selection is detached from the frozen promotion run")
        selected = decision["selected"]
        if selected == "FIGURE17":
            print("Incumbent retained; zero held development endpoints opened.")
            return
    uids = plan["folds"][fold]
    active = [u for u in uids if u in plan["optional_wires"]]
    jobs = {}
    for uid in active:
        for arm in OPEN_METHODS:
            if selected is None or arm == selected:
                jobs[uid,arm] = plan["optional_wires"][uid][arm]
        if candidate["name"] and selected in (None, candidate["name"]):
            jobs[uid,candidate["name"]] = make_wire(corpus["cards"][uid]["wires"]["COMMON"],
                                                    candidate["instruction"])
    root = ROOT/fold
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    with q.probe.runner_lock(root/"runner.lock"):
        q.probe.freeze(root/"DISPATCH.json", dict(plan=q.sha(plan),candidate=q.sha(candidate),fold=fold,
                                                  wires=[[*k,w] for k,w in jobs.items()]))
        result, _ = evaluate(root,jobs,plan["service"],corpus["cards"],judge)
    pending = result["actors_unresolved"] or any(g["status"] in PENDING for r in result["rows"]
                                                  for g in r["scores"].values())
    if pending:
        print(json.dumps(dict(status="PENDING", requests=result["physical"], stages=result["stages"])))
        return
    baseline = reference(uids)
    summary = paired(result["rows"], baseline, plan["groups"])
    closed = [r["methods"]["FIGURE17"] for r in baseline.values() if not r["methods"]["FIGURE17"]["history_open"]]
    shared_closed = {}
    for track in TRACKS:
        matches = [(r["positions"], match(r["scores"],r["positions"],track)) for r in closed]
        shared_closed[track] = dict(allocated=len(matches), common=sum(s is not None for _,s in matches),
                                    positions=sum(n for n,s in matches if s is not None),
                                    match=sum(s for _,s in matches if s is not None))
    decision = dict(plan_sha256=q.sha(plan),candidate_sha256=q.sha(candidate), fold=fold, paired=summary, shared_closed=shared_closed,
                    selected=promotion_decision(summary) if selected is None else selected,
                    **{k:v for k,v in result.items() if k!="rows"})
    q.probe.freeze(PIN.parent/("PROMOTION_DECISION.json" if selected is None else "HELD_RESULT.json"), decision)
    q.probe.freeze(HERE/("SOURCE_GROUP_PROMOTION.json" if selected is None else "SOURCE_GROUP_HELD.json"),decision)
    print(json.dumps(decision,sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","promotion","held_development"))
    parser.add_argument("appendix",type=Path)
    args = parser.parse_args()
    plan,corpus,judge = prepare(args.appendix.read_bytes())
    if args.action == "freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN, plan)
        summary = dict(plan=q.sha(plan), max_requests={}, requests_at_freeze=0)
        for fold,uids in plan["folds"].items():
            subset = [u for u in uids if u in plan["optional_wires"]]
            summary[fold] = dict(tasks=len(uids),open_tasks=len(subset),
                                 open_groups=len({plan["groups"][u] for u in subset}),
                                 open_strata=Counter(corpus["cards"][u]["stratum"] for u in subset))
            summary["max_requests"][fold] = len(subset)*(9 if fold=="promotion" else 3)
        q.probe.freeze(HERE/"SOURCE_GROUP_INVENTORY.json", summary)
        print(json.dumps(summary,sort_keys=True))
        return
    if plan != q.read(PIN):
        raise ValueError("Source-group promotion plan changed")
    run(args.action,plan,corpus,judge)


if __name__ == "__main__":
    main()
