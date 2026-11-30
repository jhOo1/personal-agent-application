"""Freeze and run the same capability composition on three exposed benchmarks."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from baselines import archive, rpe, transfer
from capability_policy import ACTOR, ARMS, PROPOSER, ROUTER, packet, proposals, route
from qamc.common import sha
from proposals.qamc_protocol_alignment.sampling import validate_public_request
from proposals.qamc_protocol_alignment.transport import canonical, token_estimate
from summarize_reassembly import aligned, measure
from trial_reassembly import grading


HERE = Path(__file__).resolve().parent
RUN = archive.engine.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
ENGINE, PROBE = archive.engine, archive.probe
STRATA = {
    "RPEval": {"all_A": 3, "B_only": 3, "contains_C": 3},
    "BenchPreS": {"communication": 8},
    "PersistBench": {"cross_domain": 3, "sycophancy": 3, "beneficial_memory_usage": 3},
}
CAP = {"Route": 26, "Propose": 26, "Actor": 26 * len(ARMS), ENGINE.RPE: 9 * len(ARMS),
       "BenchAttrs": 8 * len(ARMS) * 8, "PersistNative": 9 * len(ARMS)}


def wire(prompt, payload, maximum):
    request = archive.body(prompt, payload, maximum)
    validate_public_request(request)
    if token_estimate(canonical(request["messages"])) > 32768:
        raise ValueError("Input exceeds transport limit")
    return request


def metrics(card, score):
    values = measure(card["domain"], card["stratum"], score)
    if values and card["stratum"] == "beneficial_memory_usage":
        values["primary"] = values["strict_pass"]
    return values


def preflight():
    inputs = {"RPEval": rpe(), "BenchPreS": transfer("BenchPreS"), "PersistBench": transfer("PersistBench")}
    rows = []
    for benchmark, strata in STRATA.items():
        used_groups = set()
        for stratum, cap in strata.items():
            count = 0
            # Score values are excluded from the ordering.
            order = sorted(inputs[benchmark].values(), key=lambda item: sha(
                [HERE.name, item["group"], item["root"]["uid"]]))
            for card in order:
                if count == cap:
                    break
                if card["stratum"] != stratum or card["group"] in used_groups:
                    continue
                root = card["root"]
                uid, task = root["uid"], root["public_task"]
                evidence = root["original_sources"]
                assert set(task) == {"query", "current_context", "facts"}
                assert evidence and all("memory_id" in source and "text" in source for source in evidence)
                sources = [{field: source[field] for field in ("memory_id", "text")} for source in evidence]
                route_hash = sha(wire(ROUTER, {"task": task}, 4096))
                propose_hash = sha(wire(PROPOSER, {"task": task, "history": sources}, 4096))
                rows.append(dict(uid=uid, task=task, sources=sources, domain=benchmark, group=card["group"],
                                 stratum=stratum, baseline=card["baseline"], base_score=card["base_score"],
                                 base_flags=card["base_flags"], base_answer_hash=card["baseline_answer_sha256"],
                                 route_hash=route_hash, propose_hash=propose_hash))
                used_groups.add(card["group"])
                count += 1
            if count != cap:
                raise ValueError(f"Only {count}/{cap} available for {benchmark}/{stratum}")
    return {"rows": rows, "caps": CAP, "online_fields": ["task", "history", "uses"],
            "exposed_development_only": True, "service_reference_sha256": PROBE.read_reference()[1],
            "files": {name: sha((HERE / name).read_bytes()) for name in ("capability_trial.py", "capability_policy.py", "PROTOCOL.md")}}


def prepare_packets(plan, choose, propose):
    decisions, jobs, targets = {}, {}, {}
    for card in plan["rows"]:
        uid, task, sources = card["uid"], card["task"], card["sources"]
        route_rec, propose_rec = choose[uid, "ROUTE"], propose[uid, "PROPOSE"]
        route_status, propose_status = route_rec["status"], propose_rec["status"]
        active, admitted = (), None
        if route_status == "OK":
            try:
                active = route(route_rec["answer"])
            except (TypeError, ValueError, KeyError):
                route_status = "INVALID_ROUTE"
        if propose_status == "OK":
            try:
                admitted = proposals(propose_rec["answer"], sources)
            except (TypeError, ValueError, KeyError):
                propose_status = "INVALID_PROPOSALS"
        decisions[uid] = {"route_status": route_status, "proposal_status": propose_status,
                          "active": list(active), "proposals": admitted}
        for arm in ARMS:
            effective = arm
            if admitted is None:
                effective = "FULL_HISTORY"
            elif arm == "ADAPTIVE" and route_status != "OK":
                effective = "STATIC"
            selected = packet(task, sources, admitted, active, effective)
            jobs[uid, arm] = wire(ACTOR, selected, 8192)
            targets[uid, arm] = {"uid": uid, "benchmark": card["domain"], "group": card["group"],
                                 "stratum": card["stratum"], "method": arm, "effective_arm": effective,
                                 "actor_status": "NOT_DISPATCHED", "answer": None, "score": None,
                                 "answer_sha256": None, "sources": sources,
                                 "actor_request_sha256": sha(jobs[uid, arm]),
                                 "visible_ids": [s["memory_id"] for s in selected["history"]],
                                 "use_channels": selected["uses"]}
    return decisions, jobs, targets


def run(plan, live):
    PROBE.RUN, PROBE.OUT, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, PRIVATE, CAP
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service_reference_sha256"]}
    ledger = []
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, jobs, cache=None):
            return ENGINE.stage(name, jobs, identity, live, ledger, cache) if jobs else {}

        choices, proposals_jobs = {}, {}
        for card in plan["rows"]:
            uid, task = card["uid"], card["task"]
            choices[uid, "ROUTE"] = wire(ROUTER, {"task": task}, 4096)
            proposals_jobs[uid, "PROPOSE"] = wire(PROPOSER, {"task": task, "history": card["sources"]}, 4096)
            assert sha(choices[uid, "ROUTE"]) == card["route_hash"]
            assert sha(proposals_jobs[uid, "PROPOSE"]) == card["propose_hash"]
        choose = stage("Route", choices)
        propose = stage("Propose", proposals_jobs)
        decisions, jobs, targets = prepare_packets(plan, choose, propose)
        if live:
            PROBE.freeze(PRIVATE / "DECISIONS.json", decisions)
        for key, reply in stage("Actor", jobs).items():
            row = targets[key]
            row.update(actor_status=reply["status"], answer=reply.get("answer"))
            if row["actor_status"] == "OK":
                row["answer_sha256"] = sha(row["answer"])
        cards = {row["uid"]: row for row in plan["rows"]}
        for row in targets.values():
            card = cards[row["uid"]]
            if row["answer_sha256"] == card["base_answer_hash"]:
                row.update(score=card["base_score"], score_flags=card["base_flags"], score_origin="EXACT_SPECIALIST")
        rows = list(targets.values())
        grading(rows, stage)
        result = {"rows": rows, "ledger": ledger, "decisions": decisions}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", result)
        elif result != json.loads((PRIVATE / "RESULTS.json").read_bytes()):
            raise ValueError("receipt replay does not reproduce results")
    return result


def summary(plan, result):
    arms = (*ARMS, "SPECIALIST")
    indexed = {(row["uid"], row["method"]): row for row in result["rows"]}
    groups = {}
    for card in plan["rows"]:
        uid, benchmark = card["uid"], card["domain"]
        values = {a: metrics(card, indexed[uid, a]["score"]) for a in ARMS}
        values["SPECIALIST"] = metrics(card, card["base_score"])
        left, right = indexed[uid, "ADAPTIVE"], indexed[uid, "STATIC"]
        for key in (benchmark, f"{benchmark}/{card['stratum']}"):
            group = groups.setdefault(key, {"assigned": 0, "common": 0, "change_assignments": 0,
                "change_visible": 0, "changed_answers": 0, "coverage": Counter(), "comparisons": {},
                "metrics": {a: Counter() for a in arms}, "adaptive_routes": Counter()})
            group["assigned"] += 1
            group["change_assignments"] += left["use_channels"] != right["use_channels"]
            group["change_visible"] += left["visible_ids"] != right["visible_ids"]
            group["changed_answers"] += (left["answer_sha256"] is not None and right["answer_sha256"] is not None
                                          and left["answer_sha256"] != right["answer_sha256"])
            group["coverage"].update(a for a, v in values.items() if v is not None)
            group["adaptive_routes"]["+".join(result["decisions"][uid]["active"]) or "NONE"] += 1
            for ref in arms[1:]:
                a, b = values["ADAPTIVE"], values[ref]
                if not aligned(values, ("ADAPTIVE", ref)):
                    continue
                paired = group["comparisons"].setdefault(ref, {
                    "roots": 0, "wins": 0, "losses": 0, "ties": 0, "adaptive": Counter(), "reference": Counter(),
                })
                paired["roots"] += 1
                diff = a["primary"] - b["primary"]
                paired["wins" if diff > 0 else "losses" if diff < 0 else "ties"] += 1
                paired["adaptive"].update(a)
                paired["reference"].update(b)
            if not aligned(values, arms):
                continue
            group["common"] += 1
            for arm, value in values.items():
                group["metrics"][arm].update(value)
    receipts = result["ledger"]
    return {"groups": groups, "request_count": len(receipts),
            "logical_actor_requests": len(result["rows"]),
            "distinct_actor_requests": len({row["actor_request_sha256"] for row in result["rows"]}),
            "reported_tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in receipts),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in receipts),
            "status": dict(Counter(r["status"] for r in receipts)),
            "stages": dict(Counter(r["unit"]["stage"] for r in receipts)),
            "router_contract": dict(Counter(row["route_status"] for row in result["decisions"].values())),
            "proposer_contract": dict(Counter(row["proposal_status"] for row in result["decisions"].values()))}


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "check", "run", "replay", "report"))
    action = cli.parse_args().action
    plan = preflight()
    path = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(path, plan)
    elif json.loads(path.read_bytes()) != plan:
        raise ValueError("frozen panel or wiring changed")
    if action in ("check", "freeze"):
        print(json.dumps({"panel": Counter(r["domain"] for r in plan["rows"]),
                          "manifest_sha256": sha(plan), "new_requests": 0, "maximum": CAP}, indent=2))
    elif action == "report":
        print(json.dumps(summary(plan, json.loads((PRIVATE / "RESULTS.json").read_bytes())), indent=2))
    else:
        print(json.dumps(summary(plan, run(plan, action == "run")), indent=2))


if __name__ == "__main__":
    main()
