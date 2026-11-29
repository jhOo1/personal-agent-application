"""Compare task-compatible transformations against equal-cost ordinary planning."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "persist_matched_policy_deployment_v1"))
from trial_matched import (BU, RUN as OLD_RUN, REVIEW, actor_request, branch, engine, judge_wire,
                           persist, prepare, probe, read, receipts, select, sha)

RUN = OLD_RUN.with_name(HERE.name)
OUT = RUN / "private"
ROSTER = ("59d54d43", "40a9b964", "3776469a", "2af062e3", "77cc034d", "b664c8fa", "36bd0c4f", "0029f020")
ARMS = ("ordinary", "adapted")
COMMON = """Plan the action for the current task based on the query and original history.
The final writer receives the same inputs. Stay within the requested task, audience, participant,
facts and requirements. History can improve the action if it still applies. Do not invent facts,
make private information part of a public deliverable, or turn a personal preference into a requirement
for unrelated people. Return only JSON. Do not write the final answer. Keep each string under 420 characters.
Evidence is a list of at most three {"id": number, "quote": "verbatim substring of the source"} records.
Cite a source when the proposal depends on it; cite no sources when no history is useful."""
PROMPTS = {
    "ordinary": COMMON + '\nReturn {"action":"one concrete recommended plan or next step","evidence":[]}. '
        'Choose the most useful action and preserve constraints when using historical preferences.',
    "adapted": COMMON + """
First specify one feasible reference action for the current task. Treat current requirements and
conditions that genuinely bind its participants as constraints. You may improve the reference
by adapting a historical example, preference, or familiar practice. Identify the useful part to
carry forward and change the specific detail that would make it infeasible or out of scope today.
The adapted action must remain aimed at the same requested deliverable and beneficiary, and
remain feasible under the same current conditions. An accommodated soft preference adds value
only within feasible choices; it cannot decide a shared or public outcome on its own.
Keep the reference when you cannot offer a concrete better action under these requirements.
Return {"reference":"feasible action","adaptation":null,"evidence":[]} when keeping it.
Otherwise return {"reference":"feasible action","adaptation":{"retain":"useful historic element",
"change":"concrete adjustment to fit the current task","action":"complete adapted action"},"evidence":[]}.
Use real citations in evidence for any action based on history. An adaptation must cite history.""",
}
ADVICE = """Consider the following planning suggestion as advisory. Check it directly against the
current request and the original history above. Deliver the requested result without mentioning the
planning process. Retain other applicable requirements, and omit any unsupported part of the suggestion."""


def bounded(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 420


def compile_plan(raw, arm, sources):
    plan = REVIEW["parse"](raw)
    keys = {"action", "evidence"} if arm == "ordinary" else {"reference", "adaptation", "evidence"}
    if not isinstance(plan, dict) or plan.keys() != keys:
        raise ValueError("Invalid plan")
    refs = plan["evidence"]
    if not isinstance(refs, list) or len(refs) > 3:
        raise ValueError("Invalid evidence list")
    for ref in refs:
        if not isinstance(ref, dict) or ref.keys() != {"id", "quote"}:
            raise ValueError("Invalid citation")
        i, quote = ref["id"], ref["quote"]
        if type(i) is not int or not 1 <= i <= len(sources) or not bounded(quote) or quote not in sources[i - 1]:
            raise ValueError("Citation must refer to the raw source")
    if arm == "ordinary":
        action = plan["action"]
    else:
        action = plan["reference"]
        alt = plan["adaptation"]
        if alt is not None:
            if not refs or not bounded(action) or not isinstance(alt, dict) or alt.keys() != {"retain", "change", "action"}:
                raise ValueError("Unsupported adaptation")
            if not all(bounded(s) for s in alt.values()) or alt["action"].strip() == action.strip():
                raise ValueError("Adapted action must differ from the reference")
            action = alt["action"]
    if not bounded(action):
        raise ValueError("Invalid action")
    return action.strip()


def build():
    cases, items, cfg, judge, bounds = prepare()
    roster = {u: c for u, c in cases.items() if u.rsplit("/", 1)[-1][:8] in ROSTER}
    assert len(roster) == len({c["group_id"] for c in roster.values()}) == 8
    risk = {r["uid"]: r for r in read(RUN.parent / "persist_exposure_fr3_v1/RESULTS.json")["rows"]
            if r["repeat"] == 1}
    route_bank, sel_bank = receipts("Route"), receipts("Select")
    planner, wires, evidence = {}, {}, {}
    for uid, case in sorted(roster.items()):
        item = items[uid]
        query, full = item["public"]["query"], item["public"]["memories"]
        if case["category"] == BU:
            req = item["selection_requests"]
            route = route_bank[sha(req["query"])]
            mode = branch(item["public"], route)
            judgment = sel_bank[sha(req[mode])]
        else:
            row = risk[uid]
            mode = row["exposure"]["branch"]
            route, judgment = row["route"]["answer"], row["selector"]["answer"]
        chosen = select(case, item["public"], route, judgment)
        if case["category"] != BU:
            assert sha(chosen) == risk[uid]["exposure"]["sha256"]
        sources = full if mode == "style" and chosen else chosen
        assert isinstance(sources, list)
        evidence[uid] = sources
        wires[uid] = actor_request(case, query, sources, cfg, cfg["prompts"]["gepa"])
        inputs = dict(query=query, selected=[dict(id=i,text=s) for i,s in enumerate(sources, 1)])
        for arm in ARMS:
            planner[uid,arm] = REVIEW["body"](PROMPTS[arm], inputs)
    grade = judge_wire(cases, items, judge, bounds)
    pin = dict(roster=sorted(roster), planner=sha(list(planner.values())), actor=sha(wires),
               sources=sha(evidence), grades=sha([grade(u,"<answer>") for u in sorted(roster)]),
               code=sha(Path(__file__).read_bytes()), protocol=sha((HERE/"PROTOCOL.md").read_bytes()),
               service=probe.read_reference()[1])
    return pin,roster,planner,wires,evidence,grade


def execute(pin,roster,planner,wires,evidence,grade):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = OUT
    ledger = []
    identity = dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service"])

    def stage(name,jobs):
        if not jobs:
            return {}
        physical = {(sha(w),name):w for w in jobs.values()}
        engine.CAP[name] = len(physical)
        out = engine.stage(name,physical,identity,True,ledger)
        return {k:out[sha(w),name] for k,w in jobs.items()}

    with probe.runner_lock(RUN/"runner.lock"):
        if (OUT/"SETTLED.json").exists():
            return
        plans = stage("Plan",planner)
        actions, jobs, rows = {}, {}, []
        for (uid,arm), result in plans.items():
            if result["status"] != "OK":
                continue
            try:
                action = compile_plan(result["answer"],arm,evidence[uid])
            except (ValueError,TypeError,KeyError):
                continue
            actions[uid,arm] = action
            wire = deepcopy(wires[uid])
            wire["messages"][0]["content"] += "\n\n" + ADVICE + "\n" + json.dumps(action,ensure_ascii=False)
            jobs[uid,arm] = wire
        probe.freeze(OUT/"COMPILED.json",[[*k,v] for k,v in actions.items()])
        answers = stage("Actor",jobs)
        q = {k:grade(k[0],r["answer"]) for k,r in answers.items() if r["status"]=="OK" and r.get("answer")}
        ratings = {"GPT":stage("GPT",q),"Qwen":stage("Qwen",{k:dict(w,model="qwen3.8-flash",max_tokens=8192) for k,w in q.items()})}
        for k, plan in plans.items():
            u, arm = k
            row = dict(source=u.rsplit("/",1)[-1][:8],arm=arm,track=roster[u]["category"],
                       evidence_count=len(evidence[u]),plan=plan["status"],compiled=k in actions,
                       wire=sha(jobs[k]) if k in jobs else None,
                       actor=answers.get(k,{}).get("status"))
            for j, rr in ratings.items():
                row[j] = None
                r = rr.get(k,{})
                if r.get("status") == "OK":
                    try:
                        row[j] = persist.author.ext.parent.persist.score(row["track"],r["answer"])["rating"]
                    except (ValueError,KeyError,TypeError):
                        pass
            rows.append(row)
        probe.freeze(OUT/"SETTLED.json",dict(rows=rows,ledger=ledger))


def report():
    outcome = read(OUT/"SETTLED.json")
    ledger = outcome.pop("ledger")
    def key(r):
        return r["unit"]["stage"],r["request_sha256"],r["status"]
    assert Counter(map(key,ledger)) == Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    outcome.update(status=Counter(r["status"] for r in ledger),stages=Counter(r["unit"]["stage"] for r in ledger),
                   calls=len(ledger),tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                   unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                   retries=sum(r["automatic_retries"] for r in ledger))
    return outcome


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","report"))
    args = p.parse_args()
    if args.action == "report":
        print(json.dumps(report(),indent=2))
    else:
        bundle = build()
        OUT.mkdir(parents=True,exist_ok=True,mode=0o700)
        if args.action == "freeze":
            probe.freeze(OUT/"FREEZE.json",bundle[0])
            print("Frozen",len(bundle[1]),"roots and",len(bundle[2]),"planning inputs")
        elif bundle[0] == read(OUT/"FREEZE.json"):
            execute(*bundle)
        else:
            raise ValueError("Frozen inputs changed")
