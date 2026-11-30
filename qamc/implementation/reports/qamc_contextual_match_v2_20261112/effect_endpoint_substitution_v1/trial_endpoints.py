"""Run matched complete answer generation and zero-edit endpoint selection."""

import argparse
from collections import Counter
import json
from pathlib import Path

import capability_trial as parent
from capability_policy import LANES
from endpoint_policy import PROMPTS, actor_prompt, choice_packet, select
from qamc.common import sha
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = parent.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
PROBE, ENGINE = parent.PROBE, parent.ENGINE
ENDPOINTS = ("task_only", "memory")
CAPS = {"Actor": 52, "Choose": 52, ENGINE.RPE: 18, "BenchAttrs": 128, "PersistNative": 18}


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    pin = read(parent.PRIVATE / "FROZEN.json")
    upstream = read(parent.PRIVATE / "RESULTS.json")
    service = PROBE.read_reference()[1]
    if not pin["exposed_development_only"] or pin["service_reference_sha256"] != service:
        raise ValueError("parent panel or service drift")
    adaptive = {row["uid"]: row for row in upstream["rows"] if row["method"] == "ADAPTIVE"}
    rows = []
    for card in pin["rows"]:
        uid = card["uid"]
        route = upstream["decisions"][uid]
        reference = adaptive[uid]
        if reference["actor_status"] != "OK":
            raise ValueError("upstream Actor unavailable")
        active = route["active"] if route["route_status"] == "OK" else list(LANES)
        prompt = actor_prompt(active)
        task = card["task"]
        memory = {"task": task, "history": card["sources"], "uses": reference["use_channels"]}
        empty = {"task": task, "history": [], "uses": {}}
        rows.append({"card": card, "reference": reference, "active": active,
                     "route_status": route["route_status"], "wires": {
            "task_only": parent.wire(prompt, empty, 8192), "memory": parent.wire(prompt, memory, 8192),
        }})
    if Counter(item["card"]["domain"] for item in rows) != {"RPEval": 9, "BenchPreS": 8, "PersistBench": 9}:
        raise ValueError("unexpected benchmark distribution")
    return {"exposed_development_only": True, "rows": rows, "service_reference_sha256": service,
            "upstream_sha256": sha(upstream), "panel_sha256": sha(pin), "caps": CAPS,
            "files": {name: sha((HERE / name).read_bytes()) for name in
                      ("trial_endpoints.py", "endpoint_policy.py", "PROTOCOL.md")}}


def execute(plan, live):
    PROBE.RUN, PROBE.OUT, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, PRIVATE, CAPS
    ledger = []
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service_reference_sha256"]}
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, jobs, cache=None):
            return ENGINE.stage(name, jobs, identity, live, ledger, cache) if jobs else {}

        jobs = {(item["card"]["uid"], method): wire
                for item in plan["rows"] for method, wire in item["wires"].items()}
        replies = stage("Actor", jobs)
        variants, packets, choices, skipped = {}, {}, {}, {}
        for item in plan["rows"]:
            card = item["card"]
            uid = card["uid"]
            for arm in ENDPOINTS:
                reply = replies[uid, arm]
                variants[uid, arm] = {"uid": uid, "method": arm, "answer": reply["answer"],
                    "actor_status": reply["status"], "actor_request_sha256": sha(jobs[uid, arm]),
                    "score": None, "benchmark": card["domain"], "stratum": card["stratum"],
                    "sources": card["sources"]}
            task_only, memory = (variants[uid, arm] for arm in ENDPOINTS)
            if task_only["actor_status"] != "OK" or memory["actor_status"] != "OK":
                skipped[uid] = "MISSING_ENDPOINT"
                continue
            if task_only["answer"] == memory["answer"]:
                skipped[uid] = "IDENTICAL"
                continue
            packet = choice_packet(card["task"], card["sources"], task_only["answer"], memory["answer"])
            try:
                wires = {arm: parent.wire(prompt, packet, 4096) for arm, prompt in PROMPTS.items()}
            except ValueError as error:
                if str(error) != "Input exceeds transport limit":
                    raise
                skipped[uid] = "COMPARISON_INPUT_LIMIT"
                continue
            packets[uid] = packet
            choices.update({(uid, arm): wire for arm, wire in wires.items()})
        returned = stage("Choose", choices)
        selections = []
        for item in plan["rows"]:
            uid = item["card"]["uid"]
            available = [arm for arm in ENDPOINTS if variants[uid, arm]["actor_status"] == "OK"]
            for arm in PROMPTS:
                selected = available[0] if available else None
                witness = None
                receipt = returned.get((uid, arm))
                if receipt is None:
                    status = skipped[uid]
                else:
                    status = receipt["status"]
                    if status == "OK":
                        try:
                            selected, witness = select(arm, receipt["answer"], packets[uid])
                        except (TypeError, ValueError, KeyError):
                            status = "INVALID_CHOICE"
                selections.append({"uid": uid, "method": arm, "endpoint": selected, "status": status,
                                   "witness": witness})
        endpoint_rows = list(variants.values())
        for row in endpoint_rows:
            if row["actor_status"] == "OK":
                row["answer_sha256"] = sha(row["answer"])
        grading(endpoint_rows, stage)
        outcome = {"endpoints": endpoint_rows, "selections": selections, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", outcome)
        elif read(PRIVATE / "RESULTS.json") != outcome:
            raise ValueError("offline endpoint replay drift")
        return outcome


def compare(group, metrics, flags):
    group["assigned"] += 1
    group["coverage"].update(k for k, value in metrics.items() if value is not None)
    if parent.aligned(metrics, metrics.keys()):
        group["common"] += 1
        for arm, value in metrics.items():
            group["common_scores"].setdefault(arm, Counter()).update(value)
    for reference in (*ENDPOINTS, "GENERIC", "ADAPTIVE_V1", "SPECIALIST"):
        if not parent.aligned(metrics, ("EFFECT", reference)):
            continue
        a, b = metrics["EFFECT"], metrics[reference]
        pair = group["pairs"].setdefault(reference, {"common": 0, "effect": Counter(),
                         "reference": Counter(), "direction": Counter(), "unflagged": Counter()})
        pair["common"] += 1
        pair["effect"].update(a)
        pair["reference"].update(b)
        delta = a["primary"] - b["primary"]
        pair["direction"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
        if flags["EFFECT"] == flags[reference] == []:
            pair["unflagged"].update(roots=1, effect=a["primary"], reference=b["primary"],
                                     positions=a["positions"])


def summarize(plan, outcome):
    endpoints = {(row["uid"], row["method"]): row for row in outcome["endpoints"]}
    strategies = {(row["uid"], row["method"]): row for row in outcome["selections"]}
    groups = {}
    for item in plan["rows"]:
        card = item["card"]
        uid, domain = card["uid"], card["domain"]
        chosen = {arm: strategies[uid, arm] for arm in PROMPTS}
        refs = {arm: endpoints[uid, arm] for arm in ENDPOINTS}
        refs.update({arm: endpoints.get((uid, row["endpoint"]), {}) for arm, row in chosen.items()})
        refs["ADAPTIVE_V1"] = item["reference"]
        refs["SPECIALIST"] = {"score": card["base_score"], "score_flags": card["base_flags"]}
        metrics = {arm: parent.metrics(card, row.get("score")) for arm, row in refs.items()}
        flags = {arm: row.get("score_flags") for arm, row in refs.items()}
        for tag in (domain, domain + "/" + card["stratum"]):
            group = groups.setdefault(tag, {"assigned": 0, "common": 0, "coverage": Counter(),
                                            "common_scores": {}, "pairs": {}, "selections": Counter()})
            group["selections"]["route/" + item["route_status"]] += 1
            for arm, row in chosen.items():
                group["selections"][arm + "/" + str(row["endpoint"])] += 1
                group["selections"][arm + "/" + row["status"]] += 1
            compare(group, metrics, flags)
    ledger = outcome["ledger"]
    return {"groups": groups, "requests": len(ledger), "stages": Counter(r["unit"]["stage"] for r in ledger),
            "request_status": Counter(r["status"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "run", "replay", "report"))
    mode = cli.parse_args().mode
    plan = prepare()
    pin = PRIVATE / "FROZEN.json"
    if mode == "freeze":
        PROBE.freeze(pin, plan)
        report = {"manifest_sha256": sha(plan), "panel": Counter(x["card"]["domain"] for x in plan["rows"]),
                  "caps": CAPS, "requests": 0}
    else:
        if read(pin) != plan:
            raise ValueError("frozen endpoint plan drift")
        result = read(PRIVATE / "RESULTS.json") if mode == "report" else execute(plan, mode == "run")
        report = summarize(plan, result)
    print(json.dumps(report, indent=2, sort_keys=True))
