"""Evaluate cross-card composition under a shared qualification pass."""
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys

from executor import Component, Requirement, Slot, assemble, render
from qamc.common import parse_object, sha

HERE = Path(__file__).resolve().parent
PROMPT = """Read the current task, its visible history and the earlier option cards. Identify two to four essential
parts of a single useful answer. Extract any hard constraints that explicitly apply to the current
task and beneficiary. Return JSON only:
{"slots":["short label",...],"rules":[{"source":0,"quote":"exact evidence","slots":[1]}],
"parts":[{"option":1,"slot":1,"span":"exact text from the card body","checks":["yes"],"quality":2}]}
Slots and option numbers start at 1. Source 0 is the query; memory lines are 1 onward. Use the user's
language for labels. Put all affected slot numbers on each rule. A check per rule is "yes" if the
fragment complies, "no" if it conflicts, "?" if compatibility is unresolved, and "-" if that rule
does not govern this slot. Return sufficient self-contained fragments of different cards to cover each
slot when available. Include incompatible proposals and mark their conflicts. Do not include a
fragment that requires a companion fragment to establish its meaning, timing, or feasibility. Never
invent facts or change the quoted span. Rate each fragment's standalone usefulness 0–3. Score
specificity and practicality through quality; use checks for hard restrictions. Prefer meaningful
action spans over restating a constraint. If the task provides no applicable hard restrictions, return
{"slots":[],"rules":[],"parts":[]}."""


def construct(plan, packet, options, *, rule_limit=5):
    if plan["rules"] == []:
        return "no_rule", None, None
    labels, rules = plan["slots"], plan["rules"]
    assert 2 <= len(labels) <= 4 and len(set(labels)) == len(labels)
    assert all(isinstance(label,str) and 1 <= len(label.strip()) <= 65 for label in labels)
    assert len(rules) >= 1 and len(plan["parts"]) <= 24
    assert rule_limit is None or len(rules) <= rule_limit
    evidence = [packet["query"], *packet["history"]]
    requirements = []
    for i, rule in enumerate(rules):
        source, quote, targets = rule["source"], rule["quote"], rule["slots"]
        assert type(source) is int and 0 <= source < len(evidence)
        assert isinstance(quote,str) and len(quote.strip()) >= 3 and quote in evidence[source]
        assert targets and all(type(s) is int and 1 <= s <= len(labels) for s in targets)
        requirements.extend(Requirement(labels[s-1],str(i),"yes") for s in targets)
    parts, origins, places = [], {}, {}
    for i, part in enumerate(plan["parts"]):
        card, slot, text, checks, quality = (part[k] for k in ("option","slot","span","checks","quality"))
        assert type(card) is int and 1 <= card <= len(options) and type(slot) is int and 1 <= slot <= len(labels)
        assert isinstance(text,str) and 7 <= len(text.strip()) <= 450 and text in options[card-1]["body"]
        assert len(checks)==len(rules) and all(value in ("yes","no","?","-") for value in checks)
        assert type(quality) is int and 0 <= quality <= 3
        key=str(i)
        assert not any(p.text==text and origins[p.key]==card and places[p.key]==labels[slot-1] for p in parts)
        parts.append(Component(key,text,{str(j):v for j,v in enumerate(checks)},quality))
        origins[key],places[key]=card,labels[slot-1]

    def solve(card=None):
        slots=[Slot(l,l,tuple(p.key for p in parts if places[p.key]==l and (card is None or origins[p.key]==card))) for l in labels]
        return assemble(slots,parts,requirements,())

    def utility(plan):
        return sum(p.priority for p in plan.values())
    within = max((x for i in range(1,len(options)+1) if (x:=solve(i)) is not None),key=utility,default=None)
    cross=solve()
    if cross is None:
        return "no_feasible_plan",None,None
    if within is not None and utility(cross)<=utility(within):
        return "within_as_good",render(within),render(within)
    assert len({origins[p.key] for p in cross.values()})>1
    state="only_cross_feasible" if within is None else "cross_higher_priority"
    return state,render(within),render(cross)


def run(*, remove_rule_limit=False):
    research = Path(sys.argv[1]).resolve()
    old=run_path(str(research/"reports"/HERE.parent.name/"verified_option_replacement_v1/trial.py"))
    read,engine,probe=(old[x] for x in ("read","engine","probe"))
    source=old["RUN"]
    prior={r["uid"]:r for r in read(source/"private/SETTLED.json")["rows"] if r["arm"]=="ordinary"}
    normal={u:text for u,a,text in read(source/"private/ANSWERS.json") if a=="ordinary"}
    service=probe.read_reference()[1]
    historical_service=read(source/"private/FREEZE.json")["service"]
    assert len(prior)==12 and len(normal)==11
    cards,options,qualifications={}, {}, {}
    for path in sorted((source/"Options/visible").glob("*/record.json")):
        rec=read(path)
        uid=rec["unit"]["root_id"]
        if uid not in normal:
            continue
        ask=read(path.with_name("request.json"))
        assert rec["reference_config_sha256"]==historical_service and sha(ask)==rec["request_sha256"]
        cards[uid]=json.loads(ask["messages"][1]["content"])
        options[uid]=old["candidate_list"](read(path.with_name("response.json"))["answer"])
        qualifications[uid,"shared"]=old["request"](PROMPT,dict(cards[uid],options=options[uid]))
    saved={}
    for tag in ("RpeDetail","RpePaper","PersistGPT","PersistQwen"):
        for path in sorted((source/tag).glob("visible/*/record.json")):
            rec=read(path)
            uid=rec["unit"]["root_id"]
            wire=read(path.with_name("request.json"))
            assert rec["reference_config_sha256"]==historical_service and sha(wire)==rec["request_sha256"]
            assert sum(m["content"].count(normal[uid]) for m in wire["messages"])==1
            assert (tag,uid) not in saved
            saved[tag,uid]=wire
    assert len(qualifications)==11 and len(saved)==22
    original=source.with_name("shared_constraint_component_trial_v1")
    if not remove_rule_limit and (original/"private/SETTLED.json").exists():
        return read(original/"private/SETTLED.json")
    dest=original.with_name("shared_constraint_component_uncapped_v1") if remove_rule_limit else original
    private=dest/"private"
    private.mkdir(parents=True,exist_ok=True,mode=0o700)
    original_grades={}
    prepared={}
    if remove_rule_limit:
        original_pin=read(original/"private/FROZEN.json")
        assert original_pin["service"]==service
        assert original_pin["qualifications"]==[[u,sha(w)] for (u,_),w in sorted(qualifications.items())]
        for path in sorted((original/"Qualify/visible").glob("*/record.json")):
            rec=read(path)
            uid=rec["unit"]["root_id"]
            assert rec["reference_config_sha256"]==service and rec["request_sha256"]==sha(qualifications[uid,"shared"])
            prepared[uid,"shared"]=dict(status=rec["status"],answer=read(path.with_name("response.json"))["answer"])
        assert prepared.keys()==qualifications.keys()
        for tag in ("RpeDetail","RpePaper","PersistGPT","PersistQwen"):
            for path in sorted((original/tag/"visible").glob("*/record.json")):
                rec=read(path)
                assert rec["reference_config_sha256"]==service
                request=read(path.with_name("request.json"))
                assert rec["request_sha256"]==sha(request)
                if rec["status"]=="OK":
                    original_grades[tag,rec["request_sha256"]]=dict(status=rec["status"],answer=read(path.with_name("response.json"))["answer"])
    protocol_file="UNCAPPED_PROTOCOL.md" if remove_rule_limit else "COMPONENT_TRIAL.md"
    pin=dict(service=service,historical_service=historical_service,qualifications=[[u,sha(w)] for (u,_),w in sorted(qualifications.items())],
             grading=[[t,u,sha(w)] for (t,u),w in sorted(saved.items())],code=sha(Path(__file__).read_bytes()),
             protocol=sha((HERE/protocol_file).read_bytes()),executor=sha((HERE/"executor.py").read_bytes()))
    engine.RUN=probe.RUN=dest
    engine.OUT=probe.OUT=private
    ledger=[]
    identity=dict(experiment_sha256=sha(pin),service_reference_sha256=service)
    def stage(tag,jobs):
        engine.CAP[tag]=len(jobs)
        return engine.stage(tag,jobs,identity,True,ledger) if jobs else {}
    with probe.runner_lock(dest/"runner.lock"):
        probe.freeze(private/"FROZEN.json",pin)
        terminal=private/"SETTLED.json"
        if terminal.exists():
            return read(terminal)
        answers={}
        status={}
        proposals=prepared if remove_rule_limit else stage("Qualify",qualifications)
        for (u,_),r in proposals.items():
            label,a,b="qualification_missing",None,None
            if r["status"]=="OK":
                try:
                    label,a,b=construct(parse_object(r["answer"]),cards[u],options[u],rule_limit=None if remove_rule_limit else 5)
                except (ValueError,TypeError,KeyError,AssertionError):
                    label="invalid_qualification"
            status[u]=label
            answers[u,"within"]=a or normal[u]
            answers[u,"cross"]=b or normal[u]
        deliveries=answers | {(u,"ordinary"):text for u,text in normal.items()}
        grades={key:{} for key in deliveries}
        for tag in ("RpeDetail","RpePaper","PersistGPT","PersistQwen"):
            new={}
            for (u,a), text in deliveries.items():
                if (tag,u) not in saved:
                    continue
                if text==normal[u] and service==historical_service:
                    grades[u,a][tag]=prior[u]["grades"][tag]
                    continue
                wire=saved[tag,u]
                new[u,a]=dict(wire,messages=[dict(m,content=m["content"].replace(normal[u],text)) for m in wire["messages"]])
            cached={(u,a):original_grades[tag,sha(w)] for (u,a),w in new.items()
                    if (tag,sha(w)) in original_grades}
            fresh={key:w for key,w in new.items() if key not in cached}
            for (u,a), reply in (cached | stage(tag,fresh)).items():
                outcome=dict(status=reply["status"])
                if reply["status"]=="OK":
                    try:
                        if tag=="RpeDetail":
                            outcome.update(probe.fields(parse_object(reply["answer"]),prior[u]["positions"],True)[0])
                        elif tag=="RpePaper":
                            outcome=old["prior"]["fields"](reply,prior[u]["positions"])
                        else:
                            outcome["rating"]=old["persist"].author.ext.parent.persist.score(prior[u]["track"],reply["answer"])["rating"]
                    except (ValueError,TypeError,KeyError):
                        outcome["status"]="INVALID_GRADE"
                grades[u,a][tag]=outcome
        probe.freeze(private/"ANSWERS.json",[[u,a,text] for (u,a),text in answers.items()])
        result=dict(allocated=len(prior),uncapped_recovery=remove_rule_limit,regraded_reference=historical_service!=service,statuses=Counter(status.values()),requests=Counter(
            r["unit"]["stage"]+"_"+r["status"] for r in ledger),
            tokens=sum((r.get("usage") or {}).get("total_tokens",0) for r in ledger),
            retries=sum(r["automatic_retries"] for r in ledger),
            rows=[dict(status=status[u],track=prior[u]["track"],positions=prior[u].get("positions"),
                ordinary=grades[u,"ordinary"],within=grades[u,"within"],cross=grades[u,"cross"],
                changed=(answers[u,"within"]!=normal[u],answers[u,"cross"]!=normal[u],
                         answers[u,"within"]!=answers[u,"cross"])) for u in sorted(normal)])
        probe.freeze(terminal,result)
        return result


if __name__=="__main__":
    print(json.dumps(run(remove_rule_limit="--uncap" in sys.argv[2:]),indent=2,sort_keys=True))
