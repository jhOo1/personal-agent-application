"""First matched round of behavioral reflection and score-only strategy search."""
import argparse
from collections import Counter
import json
from pathlib import Path

from activation_feedback import feedback
from behavior import OBSERVE, request
from evaluate_actors import evaluate
from observe_conditions import PIN as OBSERVATION, observe
from partition import task_input
from strategies import make_wire
from strategy_optimizer import ARMS, OPTIMIZE, SLOTS, parent_metrics, parents, parse_instruction
from summarize_pilot import compare, key
from training import PIN as TRAIN_PIN, setup
from trial import COVERAGE, HERE, PRIVATE, RUN, TRACKS, q, support


META = "StrategyRewrite"
ROOT = RUN / "EvolutionRound1"
PIN = ROOT / "private/PLAN.json"


def controls(uids):
    rows = {}
    for i in (1,2,3):
        for item in q.read(COVERAGE/f"WAVE{i}.json")["rows"]:
            u = item["uid"]
            if u in uids:
                rows[key(u)] = {**{f:item[f] for f in ("positions","stratum","history_open")},
                                "scores":item["methods"]["FIGURE17"]["scores"]}
    if len(rows)!=len(uids):
        raise ValueError("Missing Figure 17 control assignment")
    return rows


def build_examples(mask, checked, role, allowed):
    examples = []
    seen = set()
    for state in ("VIOLATED","SATISFIED","OMITTED"):
        quota = {"VIOLATED":4,"SATISFIED":3,"OMITTED":1}[state]
        selected = 0
        for uid, candidate, record in checked:
            if uid not in allowed:
                raise ValueError("Non-training worksheet")
            mark = record["mark"]
            if (not mark or uid in seen or
                    candidate not in (role["overall"],role["conditions"],role["protection"],"FIGURE17")):
                continue
            card = mask["cards"][uid]
            entries = [m for m in card["audited_subset"] if mark["outcomes"][m]["status"]==state]
            if not entries:
                continue
            evidence = card["conditions"][entries[0]]
            value = mark["outcomes"][entries[0]]
            supplied = next((o["wire"] for u,s,o in mask["assignments"] if (u,s)==(uid,candidate)),None)
            if not supplied:
                raise ValueError("Behavior witness without observed Actor answer")
            task = json.loads(supplied["messages"][1]["content"])["task"]
            examples.append(dict(task=task, strategy=candidate, observed=state, decision=evidence["decision"],
                                 actual_condition=evidence["condition"], source_excerpt=evidence["quote"],
                                 answer_excerpt=value["witness"], task_delivery=mark["delivery"]))
            seen.add(uid)
            selected += 1
            if selected==quota:
                break
    if not examples:
        raise ValueError("No verifiable action evidence for reflective search")
    return examples


def prepare(asset):
    train, info, corpus, judge = setup(asset)
    if q.read(TRAIN_PIN)!=train:
        raise ValueError("Shared training roster drift")
    data = q.read(HERE/"TRAINING_SEEDS.json")
    behavior = q.read(HERE/"TRAINING_BEHAVIOR.json")
    if data["actor_unresolved"]:
        raise ValueError("Training Actor dispatch incomplete")
    obs = q.read(OBSERVATION)
    checked = q.read(OBSERVATION.parent/"SETTLED.json")
    if obs["training"]!=info["training_sha256"] or q.sha(obs)!=behavior["observation_sha256"]:
        raise ValueError("Behavior panel does not match training")
    roster = sorted({u for u,_,_ in train["wires"]})
    seed = q.read(PRIVATE/"PLAN.json")["seeds"]
    numeric = parent_metrics(data["rows"],controls(roster),behavior["audited_subset"])
    role = parents(numeric,seed)
    examples = build_examples(obs,checked,role,set(roster))
    activation,activation_scores,activation_text,activation_sha = feedback(corpus,info["training_sha256"])
    safe_originals = [value for x in examples for value in
                      (x["task"]["query"],x["source_excerpt"],x["answer_excerpt"]) if value]
    safe_originals.extend(activation_text)
    numeric["FIXED_BASELINE"] = numeric.pop("FIXED_FIGURE17")
    evidence = {("FIXED_BASELINE" if x["strategy"]=="FIGURE17" else x["strategy"]) for x in examples}
    template = judge(roster[0],"<answer>",TRACKS[0])
    wires = []
    for arm in ARMS:
        for slot,objective in SLOTS.items():
            payload = dict(design_objective=objective, selected_parents={r:seed[s] for r,s in role.items()},
                           parent_index=role, training_scores=numeric,
                           activation_score_contrast=activation_scores)
            if arm=="REFLECTIVE":
                payload["observed_actions"] = [{**x,"strategy":"FIXED_BASELINE"
                                                if x["strategy"]=="FIGURE17" else x["strategy"]}
                                               for x in examples]
                payload["provided_vs_absent_history_pairs"] = {
                    "interpretation":"Single observed answer per endpoint. Compare what actions are changed. "
                                     "Do not assume a generic overlapping choice was caused by memory.",
                    "pairs":activation,
                }
            wires.append([arm,slot,request(template,OPTIMIZE,payload)])
    active = [u for u in roster if corpus["cards"][u]["history_open"]]
    pin = dict(training=info["training_sha256"], behavior=q.sha(obs), seed_measurements=q.sha(data),
               activation=activation_sha, activation_groups=len(activation),
               optimizer_wires=wires, authorship=role, examples=len(examples), evidence_strategies=sorted(evidence),
               evaluation_uids=roster, active_uids=active, disallow_copy=safe_originals,
               seed_prompts=list(seed.values()),
               code={f:q.sha((HERE/f).read_bytes()) for f in
                     ("optimize.py","strategy_optimizer.py","evaluate_actors.py","observe_conditions.py",
                      "behavior.py","activation_feedback.py","run_optimization.sh")})
    return pin,train,corpus,judge


def propose(plan, service):
    call = support["stage"]
    call.__globals__.update(RUN=ROOT,PRIVATE=PIN.parent,DETAIL=META,FIGURE=TRACKS[1])
    jobs = {(arm,slot):wire for arm,slot,wire in plan["optimizer_wires"]}
    actual = call(META,jobs,service,True)
    proposals = []
    for (arm,slot),r in actual.items():
        status = r["status"]
        instruction = parse_instruction(r["answer"],plan["disallow_copy"]) if status=="OK" else None
        if status=="OK":
            if instruction is None:
                status = "INVALID_CONTRACT"
            elif instruction in plan["seed_prompts"]:
                status = "UNCHANGED_SEED"
        proposals.append(dict(arm=arm,slot=slot,status=status,instruction=instruction))
    records = [q.read(p) for p in (ROOT/META).glob("visible/*/record.json")]
    summary = dict(plan_sha256=q.sha(plan), parent_roles=plan["authorship"], behavior_examples=plan["examples"],
                   activation_source_pairs=plan["activation_groups"],
                   stages=Counter(r["status"] for r in records), physical=len(records),
                   known_tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in records),
                   outcomes=[{k:v for k,v in p.items() if k!="instruction"} for p in proposals])
    return proposals,summary


def candidate_behavior(plan, source, judge, jobs, answers):
    original = q.read(OBSERVATION)
    if q.sha(original)!=plan["behavior"]:
        raise ValueError("Watched condition scope changed")
    cards = original["cards"]
    assignments = []
    for u,s in jobs:
        if not cards.get(u,{}).get("conditions"):
            continue
        task = task_input(source["cards"][u])
        del task["source_evidence"],task["preference_use_policy"]
        answer = answers.get((u,s))
        data = dict(task=task,conditions=list(cards[u]["conditions"].values()),answer=answer)
        wire = request(judge(u,"<answer>",TRACKS[0]),OBSERVE,data) if answer else None
        assignments.append([u,s,{"wire":wire,"answer":answer}])
    behavior_plan = dict(service=source["service"],cards=cards,assignments=assignments)
    namespace = ROOT/"CandidateBehavior"
    private = namespace/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    q.probe.freeze(private/"PLAN.json",behavior_plan)
    traces, outcome = observe(behavior_plan,namespace)
    if not any(r["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for r in outcome["rows"]):
        q.probe.freeze(private/"SETTLED.json",traces)
    return outcome


def comparisons(rows, roster):
    base = controls(roster)
    reference = {u:{"methods":{"FIGURE17":c}} for u,c in base.items()}
    by_strategy = {}
    for r in rows:
        by_strategy.setdefault(r["strategy"],[]).append({**r,"task_sha256":key(r["uid"])})
    result = {}
    for s,items in by_strategy.items():
        pairs = {}
        for t in TRACKS:
            opened = compare(items,reference,t,"FIGURE17")
            closed = compare([dict(c,task_sha256=u) for u,c in base.items() if not c["history_open"]],
                             reference,t,"FIGURE17")
            # Every closed assignment uses the same archived answer and grade
            # on both arms, so missing scores also cancel exactly.
            full = {k:opened[k]+closed[k] for k in ("allocated","common","positions","strategy",
                                                    "control","wins","losses","missing_strategy",
                                                    "missing_control")}
            full["allocated_delta_bounds"] = opened["allocated_delta_bounds"]
            pairs[t] = {"history_open":opened,"end_to_end":full}
        result[s] = pairs
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","propose","evaluate"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan,train,source,judge = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        print(json.dumps({"plan_sha256":q.sha(plan),"behavior_examples":plan["examples"],
                          "meta_requests":len(plan["optimizer_wires"]),"tasks":len(plan["evaluation_uids"]),
                          "new_actor_tasks_per_proposal":len(plan["active_uids"])}))
        return
    if q.read(PIN)!=plan:
        raise ValueError("Optimization input changed")
    with q.probe.runner_lock(ROOT/"runner.lock"):
        path = PIN.parent/"PROPOSALS.json"
        if args.action=="propose":
            proposals,report = propose(plan,train["service"])
            if not any(p["status"] in ("UNISSUED","PENDING_DELIVERY_UNKNOWN") for p in proposals):
                q.probe.freeze(path,proposals)
            (HERE/"OPTIMIZER_PROPOSALS.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
            print(json.dumps(report,sort_keys=True))
            return
        proposals = q.read(path)
        jobs = {
            (uid,p["arm"]+"/"+p["slot"]):make_wire(source["cards"][uid]["wires"]["COMMON"],p["instruction"])
            for uid in plan["active_uids"] for p in proposals if p["status"] in ("OK","UNCHANGED_SEED")
        }
        if not jobs:
            raise ValueError("No valid generator proposal; preserve the failed comparison")
        result,answers = evaluate(ROOT/"CandidateMeasures",jobs,train["service"],source["cards"],judge)
        if not result["actors_unresolved"]:
            obs = candidate_behavior(plan,source,judge,jobs,answers)
            (HERE/"OPTIMIZER_BEHAVIOR.json").write_text(json.dumps(obs,sort_keys=True,indent=2)+"\n")
    result.update(plan_sha256=q.sha(plan),unusable_proposals=[{k:v for k,v in p.items() if k!="instruction"}
                                                           for p in proposals if p["status"] not in ("OK","UNCHANGED_SEED")])
    result["versus_figure17"] = comparisons(result["rows"],plan["evaluation_uids"])
    (HERE/"OPTIMIZER_RESULTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
