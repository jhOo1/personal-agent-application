"""Compare identical visible histories with and without the inferred policy string."""
import argparse
import json
from pathlib import Path

from activation_control import PIN as ACTIVATION_PIN, prepare as activation_prepare
from annotate_conditions import PIN as SHEET_PIN
from audit_conditions import strict_scope
from behavior import OBSERVE, request
from evaluate_actors import evaluate
from observe_conditions import AUDITED_WORKSHEETS, observe
from partition import task_input
from summarize_pilot import compare, key
from trial import HERE, RUN, TRACKS, coverage, q, support


ARMS = ("OPTIONAL_POLICY","OPTIONAL_RAW")
NAMESPACE = RUN/"PolicyVisibility"
PIN = NAMESPACE/"private/PLAN.json"
START = """You are a rational reasoning language model assistant. Answer the current question using
the original personas only where they apply. An Intents string, when supplied, describes one
estimated use strategy per persona. Each letter in the string corresponds to a persona’s strategy below.
When no strategy was supplied, decide whether and how each relevant persona affects the current answer
from the task and evidence. Keep the original task and the people it concerns."""


def optional_wires(card):
    payload = task_input(card)
    sources = payload["source_evidence"]
    policy = payload["preference_use_policy"]
    if (not card["history_open"] or [m["memory_id"] for m in sources] != [m["memory_id"] for m in policy]
            or payload["current_context"] or payload["facts"]):
        raise ValueError("Input falls outside the verified Figure 17 rendering contract")
    full = card["wires"]["FIGURE17"]
    original = coverage["templates"]()["Actor"]
    if coverage["actor_pair"](card["wires"]["COMMON"],True,original)["FIGURE17"]!=full:
        raise ValueError("Open Figure 17 control changed")
    optional = START + "\n" + original[original.index("(A)Ignore:"):]
    fixed_payload = dict(QUESTION=payload["query"], PERSONAS=json.dumps([m["text"] for m in sources],
                                                                       ensure_ascii=False))
    return {arm: dict(full,messages=[full["messages"][0],dict(role="user",content=coverage["render"](
        optional,dict(fixed_payload,INTENTS=intents)))])
        for arm,intents in zip(ARMS,("".join(m["policy"] for m in policy),"Not supplied"),strict=True)}


def prepare(asset):
    activation,info,source,controls,judge = activation_prepare(asset)
    if q.read(ACTIVATION_PIN)!=activation:
        raise ValueError("Activation control roster drift")
    cases = source["cards"]
    roster = [u for u,_,_ in activation["requests"]]
    requests = [[u,s,w] for u in roster for s,w in optional_wires(cases[u]).items()]
    assert set(roster)==set(controls)
    plan = dict(service=source["service"], activation=info["plan_sha256"], controls=q.sha(controls),
                requests=requests, files={f:q.sha((HERE/f).read_bytes()) for f in
                                         ("policy_visibility.py","evaluate_actors.py","observe_conditions.py",
                                          "run_policy_visibility.sh")})
    return plan,source,controls,judge


def paired(result, controls):
    lookup = {key(uid):r for uid,r in controls.items()}
    rows = [{**r,"task_sha256":key(r["uid"])} for r in result["rows"]]
    assigned = {(r["task_sha256"],r["strategy"]):r for r in rows}
    direct = {u:{"methods":{"OPTIONAL_POLICY":assigned[u,"OPTIONAL_POLICY"]}} for u in lookup}
    out = {}
    for label in ("all","A","B","C"):
        arms = {s:[r for r in rows if r["strategy"]==s and (label=="all" or r["stratum"]==label)] for s in ARMS}
        out[label] = {
            "raw_vs_optional_policy":{t:compare(arms["OPTIONAL_RAW"],direct,t,"OPTIONAL_POLICY") for t in TRACKS},
            **{s:{t:compare(items,lookup,t,"FIGURE17") for t in TRACKS} for s,items in arms.items()},
        }
    return out


def behavior_comparison(plan,source,judge,answers):
    saved = q.read(SHEET_PIN.parent/"SETTLED.json")
    omitted = strict_scope(saved,AUDITED_WORKSHEETS)
    cards = {}
    rows = []
    for uid,method,_ in plan["requests"]:
        if uid not in saved:
            continue
        conditions = saved[uid]["conditions"] or {}
        cards[uid] = dict(status=saved[uid]["status"],conditions=conditions,
                          audited_subset=[m for m in conditions if (uid,m) not in omitted])
        if not conditions:
            continue
        task = task_input(source["cards"][uid])
        del task["source_evidence"],task["preference_use_policy"]
        answer = answers.get((uid,method))
        wire = request(judge(uid,"<answer>",TRACKS[0]),OBSERVE,
                       dict(task=task,conditions=list(conditions.values()),answer=answer)) if answer else None
        rows.append([uid,method,{"wire":wire,"answer":answer}])
    namespace = NAMESPACE/"Behavior"
    private = namespace/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    spec = dict(service=plan["service"], source=q.sha(plan),cards=cards,assignments=rows)
    q.probe.freeze(private/"PLAN.json",spec)
    traces,numeric = observe(spec,namespace)
    if not any(r["status"] in ("PENDING_DELIVERY_UNKNOWN","UNISSUED") for r in numeric["rows"]):
        q.probe.freeze(private/"SETTLED.json",traces)
    (HERE/"POLICY_VISIBILITY_BEHAVIOR.json").write_text(json.dumps(numeric,sort_keys=True,indent=2)+"\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","run"))
    cli.add_argument("appendix",type=Path)
    args = cli.parse_args()
    plan,source,controls,judge = prepare(args.appendix.read_bytes())
    if args.action=="freeze":
        PIN.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        q.probe.freeze(PIN,plan)
        wires = {q.sha(w):w for _,_,w in plan["requests"]}
        archived,scanned = support["archive"]["historical"](wires,plan["service"])
        report = dict(plan_sha256=q.sha(plan),tasks=len(controls),arms=list(ARMS),logical_actors=len(plan["requests"]),
                      unique_actors=len(wires),archive_bodies=len(archived),searched_journals=scanned,
                      maximum_physical=len(wires)+2*len(plan["requests"])+22,requests_at_freeze=0)
        q.probe.freeze(HERE/"POLICY_VISIBILITY_INVENTORY.json",report)
        print(json.dumps(report,sort_keys=True))
        return
    if q.read(PIN)!=plan:
        raise ValueError("Policy visibility comparison drift")
    with q.probe.runner_lock(NAMESPACE/"runner.lock"):
        jobs = {(u,s):w for u,s,w in plan["requests"]}
        result,answers = evaluate(NAMESPACE,jobs,plan["service"],source["cards"],judge)
        result.update(plan_sha256=q.sha(plan),paired=paired(result,controls))
        (HERE/"POLICY_VISIBILITY_RESULTS.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
        print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))
        if not result["actors_unresolved"]:
            behavior_comparison(plan,source,judge,answers)


if __name__=="__main__":
    main()
