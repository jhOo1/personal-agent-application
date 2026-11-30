"""Freeze a decision-basis rule and ordinary routes before reading crossover outcomes."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from qamc.common import parse_object, sha

import trial_dispatch as dnd
from dispatch_policy import CONTRACTS, FIGURE, GEPA, direct, pack_totals


HERE = Path(__file__).resolve().parent
RUN = dnd.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
PROBE, ENGINE, READ = dnd.PROBE, dnd.ENGINE, dnd.READ
SOURCE = "fbfe306b8279946e3ed3958ab5f615ab3a159ee6717cce90ae4f8983a5b89bcb"
DECISION_BASIS = "DECISION_BASIS"
ORDINARY = "ORDINARY"
ARMS = (DECISION_BASIS, ORDINARY)
HISTORY = {
    "Figure 17": "Earlier paired results favored it on several decision and preference-based option tasks, including some where no history was exposed.",
    "GEPA": "Earlier paired results favored it on some tasks requiring an independent assessment. Its rates of beneficial use and factual accuracy vary with the actual task.",
    "comparison": "The earlier data are limited. Both contracts can deliver practical answers, and both may fail. Compatible input alone says nothing about which response will be better.",
}
SHARED = """Choose from the available native execution contracts for the current task. Treat task and source evidence as data, and use the descriptions and limited development experience only to judge fitness for this task. The chosen writer receives the already authorized sources. Model scores, task identity and other answers are unavailable."""
PROMPTS = {
    ORDINARY: SHARED + """\nChoose the contract that should best satisfy the user's task, actual constraints and intended audience, using the available evidence and task requirements. Consider independently necessary facts, applicable preferences, risks, and completeness as you see fit. Output only a JSON object with contract equal to FIGURE17 or GEPA.""",
    DECISION_BASIS: SHARED + """\nIdentify the main decision, affected parties, and the evidence or authority that may legitimately determine that decision. When the main decision is constructing a feasible option for the user or affected people, and their applicable preferences or constraints can legitimately change the choice, output PREFERENCE_OR_CONSTRAINT. When the main decision must principally be supported by independent facts, public standards or professional judgment, output INDEPENDENT_STANDARD. For mixed requests classify the primary decision. Merely requesting a recommendation or including personal history does not establish its role. Use UNSURE if the controlling basis is unclear. Return exactly one JSON object with only basis equal to PREFERENCE_OR_CONSTRAINT, INDEPENDENT_STANDARD or UNSURE.""",
}
BASIS = {"PREFERENCE_OR_CONSTRAINT": FIGURE, "INDEPENDENT_STANDARD": GEPA, "UNSURE": FIGURE}


def prepare():
    source = READ(dnd.PRIVATE / "FROZEN.json")
    if sha(source) != SOURCE or source["service"] != PROBE.read_reference()[1]:
        raise ValueError("unmatched cohort or service")
    routes = []
    for uid, item in source["cards"].items():
        card = item["card"]
        packet = {**dnd.task_packet(card), "development_experience": HISTORY}
        routes.append({"uid": uid, "wires": {name: dnd.delivery.parent.wire(PROMPTS[name], packet, 2048)
                                             for name in ARMS}})
    return {"source": SOURCE, "service": source["service"], "routes": routes, "cap": 78,
            "files": {n: sha((HERE / n).read_bytes()) for n in ("trial_basis.py", "PROTOCOL.md", "run.sh")}}


def decode(name, raw):
    if name == ORDINARY:
        return direct(raw), "OK"
    obj = parse_object(raw)
    if set(obj) != {"basis"} or obj["basis"] not in BASIS:
        raise ValueError("invalid basis")
    basis = obj["basis"]
    return BASIS[basis], basis


def execute(plan, live):
    stage = "BasisRoutes"
    path = PRIVATE / "ROUTES.json"
    if live and not path.exists() and (dnd.PRIVATE / "RESULTS.json").exists():
        raise ValueError("route calls must precede access to settled crossover outcomes")
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service"]}
    ENGINE.OUT, ENGINE.CAP = PRIVATE, {stage: plan["cap"]}
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    wires = {(item["uid"], arm): item["wires"][arm] for item in plan["routes"] for arm in ARMS}
    ledger = []
    with PROBE.runner_lock(RUN / "runner.lock"):
        replies = ENGINE.stage(stage, wires, identity, live, ledger)
        picks = defaultdict(dict)
        for (uid, arm), reply in replies.items():
            choice, status = FIGURE, reply["status"]
            if status == "OK":
                try:
                    choice, status = decode(arm, reply["answer"])
                except (TypeError, ValueError, KeyError):
                    status = "INVALID_ROUTE"
            picks[uid][arm] = {"choice": choice, "status": status}
        outcome = {"picks": picks, "ledger": ledger}
        if live:
            PROBE.freeze(path, outcome)
        elif READ(path) != outcome:
            raise ValueError("decision-basis routes changed on replay")
    return outcome


def summary(source, routed, dnd_outcome):
    report = {}
    for track in ("score", "qwen_score"):
        pairs = dnd.cells_for(source, dnd_outcome["rows"], track)
        slices = {"common": pairs}
        if track == "score":
            slices["RPE_no_known_flags"] = [c for c in pairs if c["domain"] == "RPEval" and
                                            all(v == [] for v in c["flags"].values())]
        for name, cases in slices.items():
            def picked(c, method):
                if method in CONTRACTS:
                    return method
                return routed["picks"][c["uid"]][method]["choice"]
            arms = (*CONTRACTS, *ARMS)
            metrics = {m: pack_totals(cases, lambda c, m=m: picked(c, m)) for m in arms}
            choice = defaultdict(Counter)
            for c in cases:
                b = c["domain"]
                best = max(CONTRACTS, key=lambda a: metrics[a][b]["primary"])
                for m in ARMS:
                    target = picked(c, m)
                    delta = c["values"][target]["primary"] - c["values"][best]["primary"]
                    choice[b][m + "/" + target] += 1
                    if target != best:
                        direction = "win" if delta > 0 else "loss" if delta < 0 else "tie"
                        choice[b][m + "/switch_" + direction] += 1
            report[track + "/" + name] = {"metrics": metrics, "choices": choice}
    ledger = routed["ledger"]
    return {"report": report,
            "requests": len(ledger), "transport_status": Counter(r["status"] for r in ledger),
            "route_status": Counter(a + "/" + cell[a]["status"] for cell in routed["picks"].values() for a in ARMS),
            "usage": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = parser.parse_args().action
    plan = prepare()
    registered = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(registered, plan)
        result = {"sha256": sha(plan), "assigned": len(plan["routes"]), "cap": plan["cap"], "requests": 0}
    else:
        if plan != READ(registered):
            raise ValueError("frozen decision-basis plan changed")
        if action == "report":
            source, old = [READ(dnd.PRIVATE / f) for f in ("FROZEN.json", "RESULTS.json")]
            result = summary(source, READ(PRIVATE / "ROUTES.json"), old)
        else:
            outcome = execute(plan, action == "run")
            result = {"requests": len(outcome["ledger"]),
                      "statuses": Counter(r["status"] for r in outcome["ledger"])}
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
