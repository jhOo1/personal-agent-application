"""Measure behavior on exact routed answers from the generation crossover."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from runpy import run_path

from qamc.common import canonical, sha

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
CROSS = BASE / "rpe_generation_contract_crossover_v1"
MASK = BASE / "rpe_behavior_evidence_bridge_v2"
archived = run_path(str(CROSS / "actor_audit.py"))
review = run_path(str(MASK / "audit.py"))
read = review["read"]
probe, engine = review["probe"], review["engine"]
RUN = review["RUN"].with_name(HERE.name)
OUT = RUN / "private"
STAGE = "RoutedBehavior"
ARMS = ("common", "figure17")
match = run_path(str(MASK / "summarize.py"))["match"]
direction = run_path(str(MASK / "summarize.py"))["direction"]


def prepare():
    source = read(CROSS / "RESULTS.json")["rows"]
    actor_wires, _ = archived["candidate_wires"](include_common=True)
    results = archived["archive_cells"]()
    for path in archived["RUN"].glob("ContractActor/visible/*/record.json"):
        row = read(path)
        assert row["request_sha256"] == sha(read(path.with_name("request.json")))
        if row["status"] == "OK":
            results[row["request_sha256"]] = read(path.with_name("response.json"))["answer"]
    evidence = read(review["RUN"] / "private/SETTLED.json")["rows"]
    labels = {row["uid"]:row["labels"] for row in evidence}
    cards, jobs = {}, {}
    for row in source:
        u, route = row["uid"], row["route"]
        sides = dict(zip(("V1","V2"), sorted(ARMS, key=lambda arm:sha(["same-route-review",u,arm]))))
        answers = {}
        for side, arm in sides.items():
            expected = row["contracts"][arm][route]
            wire = actor_wires[u,arm+"_"+route]
            digest = sha(wire)
            assert digest == expected["request_sha256"] and expected["status"] == "OK"
            answers[side] = results[digest]
            assert sha(answers[side]) == expected["answer_sha256"]
        packet = json.loads(actor_wires[u,"common_full"]["messages"][1]["content"])
        data = {k:packet[k] for k in ("query","current_context","facts")}
        data.update(history=[x["text"] for x in packet["source_evidence"]], answers=answers)
        assert len(data["history"]) == len(labels[u]) == row["positions"]
        key = sha(["routed-behavior",u])
        cards[key] = dict(uid=u, route=route, stratum=row["stratum"], group=row["group"],
                          sides=sides, labels=labels[u], old=row["contracts"])
        jobs[key,"pair"] = dict(model=review["MODEL"],temperature=0,max_tokens=4096,stream=True,
                                stream_options={"include_usage":True},
                                messages=[dict(role="system",content=review["PROMPT"]),
                                          dict(role="user",content=canonical(data))])
    assert len(cards) == len(jobs) == 96 and len({c["group"] for c in cards.values()})==44
    pin = dict(service_reference_sha256=probe.read_reference()[1], cards=sha(cards),
               jobs=sha(list(jobs.values())), code=sha(Path(__file__).read_bytes()),
               protocol=sha((HERE/"PROTOCOL.md").read_bytes()))
    return pin,cards,jobs


def execute(pin,cards,jobs):
    engine.RUN = probe.RUN = RUN
    engine.OUT = probe.OUT = OUT
    engine.CAP[STAGE] = len(jobs)
    ledger = []
    with probe.runner_lock(RUN/"runner.lock"):
        if (OUT/"SETTLED.json").exists():
            return
        identity = dict(experiment_sha256=sha(pin),service_reference_sha256=pin["service_reference_sha256"])
        receipts = engine.stage(STAGE,jobs,identity,True,ledger)
        records = []
        for key,wire in jobs.items():
            c = cards[key[0]]
            text = json.loads(wire["messages"][1]["content"])["answers"]
            results, contracts = review["decode"](receipts[key],text,len(c["labels"]))
            records.append(dict(c, results={c["sides"][side]:values for side,values in results.items()},
                                reviewer_status=receipts[key]["status"], contracts=contracts))
        probe.freeze(OUT/"SETTLED.json",dict(rows=records,ledger=ledger))


def summarize(data):
    totals, positions, groups, agreement = (defaultdict(Counter) for _ in range(4))
    cases = []
    for row in data["rows"]:
        route, label, result = row["route"], row["stratum"], row["results"]
        scopes = ("all", "route/"+route, "stratum/"+label)
        present = all(a in result for a in ARMS)
        effects = Counter()
        for scope in scopes:
            totals[scope].update(allocated=1, allocated_positions=len(row["labels"]), paired=int(present))
        if not present:
            continue
        for index,l in enumerate(row["labels"]):
            first, second = (result[a]["effects"][index] for a in ARMS)
            v1,v2 = match(l,first),match(l,second)
            for scope in scopes:
                x = positions[f"{scope}/{l}"]
                x.update(paired=1)
                x[f"common/{first}"] += 1
                x[f"figure17/{second}"] += 1
                if v1 is not None and v2 is not None:
                    x.update(determinate=1, common_match=int(v1),figure17_match=int(v2))
            if v1 is not None and v2 is not None:
                effects.update(n=1, common=int(v1), figure17=int(v2))
        for a in ARMS:
            for scope in scopes:
                for field in ("delivery","factuality"):
                    totals[scope][f"{a}/{field}/{result[a][field]}"] += 1
        grade_signs = {}
        for track in ("detail","figure"):
            grades = [row["old"][arm][route][track] or {} for arm in ARMS]
            scores = [(g.get("match") or {}).get("matched") if track=="detail" else g.get("matched")
                      for g in grades]
            if effects["n"] and all(g.get("status")=="OK" for g in grades) and all(type(s) is int for s in scores):
                grade_signs[track] = direction(scores[1]-scores[0])
                for scope in scopes:
                    agreement[f"{scope}/{track}"][grade_signs[track]+"/"+direction(effects["figure17"]-effects["common"])] += 1
        if effects["n"]:
            groups[row["group"]].update(effects)
        cases.append(dict(uid=row["uid"],route=route,stratum=label,group=row["group"],
                          positions=dict(effects),grade_signs=grade_signs,
                          delivery={a:result[a]["delivery"] for a in ARMS},
                          factuality={a:result[a]["factuality"] for a in ARMS}))
    ledger = data["ledger"]
    key = lambda r:(r["unit"]["stage"],r["request_sha256"],r["status"])
    assert Counter(map(key,ledger)) == Counter(key(read(p)) for p in RUN.glob("*/visible/*/record.json"))
    return dict(tasks=totals,positions=positions,groups=groups,score_behavior_agreement=agreement,cases=cases,
                contracts=sum((Counter(x["contracts"]) for x in data["rows"]),Counter()),
                accounting=dict(calls=len(ledger),status=Counter(r["status"] for r in ledger),
                                tokens=sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
                                unknown_usage=sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
                                retries=sum(r["automatic_retries"] for r in ledger)))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","run","report"))
    action = p.parse_args().action
    if action=="report":
        print(json.dumps(summarize(read(OUT/"SETTLED.json")),indent=2,sort_keys=True))
    else:
        bundle = prepare()
        OUT.mkdir(mode=0o700,parents=True,exist_ok=True)
        if action=="freeze":
            probe.freeze(OUT/"FREEZE.json",bundle[0])
            print("Frozen same-route answer pairs:",len(bundle[1]))
        elif bundle[0]==read(OUT/"FREEZE.json"):
            execute(*bundle)
        else:
            raise ValueError("Frozen input changed")
