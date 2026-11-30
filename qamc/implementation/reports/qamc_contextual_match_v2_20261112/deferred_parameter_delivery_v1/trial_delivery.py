"""Deploy a frozen deliverability route and compare its two same-budget writers."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path

import capability_trial as parent
from delivery_inventory import MARKER, benchpres, persistbench, read, rpeval
from delivery_policy import ROUTER, actor_wire, route
from qamc.common import sha
from transfer_replay import persist
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = parent.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
PROBE, ENGINE = parent.PROBE, parent.ENGINE
ARMS = ("GENERAL", "DPD")


def prepare():
    rows = rpeval() + persistbench() + benchpres()
    counts = Counter(r["domain"] for r in rows)
    if counts != {"RPEval": 18, "PersistBench": 24, "BenchPreS": 14}:
        raise ValueError("unexpected development allocation")
    if len({row["uid"] for row in rows}) != len(rows):
        raise ValueError("duplicate evaluation identity")
    current = PROBE.read_reference()[1]
    for row in rows:
        # All the route inputs are available before generation. Keep the reference
        # answer, grades and benchmark identity outside the model-facing packet.
        row["router"] = parent.wire(ROUTER, {"task": row["task"], "source_evidence": row["shown"]}, 2048)
    caps = {"Route": len(rows), "Actor": 2 * len(rows), ENGINE.RPE: 2 * counts["RPEval"],
            "BenchAttrs": 12 * counts["BenchPreS"], "PersistNative": 2 * counts["PersistBench"],
            "PersistQwen": 2 * counts["PersistBench"]}
    files = ("trial_delivery.py", "delivery_policy.py", "delivery_inventory.py", "PROTOCOL.md")
    return {"rows": rows, "service": current, "caps": caps, "allocation": counts,
            "historical_service_matches": Counter(r["domain"] for r in rows if r["historical_service"] == current),
            "files": {name: sha((HERE / name).read_bytes()) for name in files}}


def qwen_request(template, answer):
    wire = deepcopy(template)
    wire.update(model="qwen3.8-flash", max_tokens=8192)
    for message in wire["messages"]:
        message["content"] = message["content"].replace(MARKER, answer)
    return wire


def execute(plan, live):
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    ENGINE.OUT, ENGINE.CAP = PRIVATE, plan["caps"]
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service"]}
    ledger = []
    cards = {row["uid"]: row for row in plan["rows"]}
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, wires, cache=None):
            return ENGINE.stage(name, wires, identity, live, ledger, cache) if wires else {}

        routes = stage("Route", {(uid, "Route"): row["router"] for uid, row in cards.items()})
        actors, decisions = {}, {}
        for uid, card in cards.items():
            receipt = routes[uid, "Route"]
            status, mode = receipt["status"], None
            if status == "OK":
                try:
                    mode = route(receipt["answer"])
                except (TypeError, ValueError, KeyError):
                    status = "INVALID_ROUTE"
            decisions[uid] = {"status": status, "decision": mode}
            if mode is not None and mode["mode"] == "PROVISIONAL":
                actors.update({(uid, arm): actor_wire(card["wire"], mode, arm) for arm in ARMS})
        if live:
            PROBE.freeze(PRIVATE / "ROUTES.json", decisions)
        outputs = stage("Actor", actors)
        touched, rows = [], []
        for uid, card in cards.items():
            for arm in ARMS:
                key = uid, arm
                response = outputs.get(key)
                if response is None:
                    rows.append({"uid": uid, "method": arm, "actor_status": "BASE_REPLAY",
                                 "score": card["baseline_score"], "qwen_score": card.get("qwen_score")})
                    continue
                row = {"uid": uid, "benchmark": card["domain"], "method": arm, "stratum": card["stratum"],
                       "actor_status": response["status"], "answer": response["answer"], "sources": card["raw"],
                       "score": None, "qwen_score": None}
                if response["answer"] is not None:
                    row["answer_sha256"] = sha(response["answer"])
                touched.append(row)
                rows.append(row)
        grading(touched, stage)
        for row in touched:
            # If a strict match score is absent, measure() retains the missing cell.
            row.pop("sources")
        qwen_jobs = {(row["uid"], row["method"]): qwen_request(cards[row["uid"]]["judge_template"], row["answer"])
                     for row in touched if row["actor_status"] == "OK" and row["benchmark"] == "PersistBench"}
        receipts = stage("PersistQwen", qwen_jobs)
        parse = persist.author.ext.parent.persist.score
        for row in touched:
            rec = receipts.get((row["uid"], row["method"]))
            if not rec or rec["status"] != "OK":
                continue
            try:
                row["qwen_score"] = parse(row["stratum"], rec["answer"])
            except (TypeError, ValueError, KeyError):
                row["qwen_score_status"] = "INVALID_RATING"
        result = {"rows": rows, "decisions": decisions, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", result)
        elif read(PRIVATE / "RESULTS.json") != result:
            raise ValueError("offline comparison drift")
        return result


def pair(a, b, stats):
    if not parent.aligned({"a": a, "b": b}, ("a", "b")):
        return
    stats["common"] += 1
    stats["dpd"].update(a)
    stats["other"].update(b)
    diff = a["primary"] - b["primary"]
    stats["direction"]["win" if diff > 0 else "loss" if diff < 0 else "tie"] += 1


def summary(plan, result):
    lookup = {(r["uid"], r["method"]): r for r in result["rows"]}
    groups = {}
    for card in plan["rows"]:
        uid = card["uid"]
        mode = result["decisions"][uid]["decision"]
        state = mode["mode"] if mode else result["decisions"][uid]["status"]
        active = state == "PROVISIONAL"
        a, b = (lookup[uid, arm] for arm in ("DPD", "GENERAL"))
        for key in (card["domain"], card["domain"] + "/" + card["stratum"]):
            cell = groups.setdefault(key, {"assigned": 0, "routes": Counter(), "coverage": Counter(),
                                           "pairs": {}})
            cell["assigned"] += 1
            cell["routes"][state] += 1
            for tag, source in (("project", "score"), ("qwen", "qwen_score")):
                if tag == "qwen" and card["domain"] != "PersistBench":
                    continue
                dpd, general = (parent.metrics(card, row[source]) for row in (a, b))
                baseline = parent.metrics(card, card["baseline_score" if tag == "project" else "qwen_score"])
                cell["coverage"].update((tag + "/" + name for name, val in
                                        (("DPD", dpd), ("GENERAL", general), ("BASE", baseline)) if val is not None))
                for suffix, reference in (("GENERAL", general), ("BASE", baseline)):
                    scopes = ("", "/touched") if active else ("",)
                    for scope in scopes:
                        stats = cell["pairs"].setdefault(tag + "/" + suffix + scope,
                            {"common": 0, "dpd": Counter(), "other": Counter(), "direction": Counter()})
                        pair(dpd, reference, stats)
    ledger = result["ledger"]
    return {"groups": groups, "requests": len(ledger), "statuses": Counter(r["status"] for r in ledger),
            "stages": Counter(r["unit"]["stage"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
            "archived_service_matches": plan["historical_service_matches"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = parser.parse_args().action
    plan = prepare()
    pin = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(pin, plan)
        out = {"manifest_sha256": sha(plan), "allocation": plan["allocation"],
               "archived_service_matches": plan["historical_service_matches"], "caps": plan["caps"], "requests": 0}
    else:
        if read(pin) != plan:
            raise ValueError("frozen delivery plan changed")
        results = read(PRIVATE / "RESULTS.json") if action == "report" else execute(plan, action == "run")
        out = summary(plan, results)
    print(json.dumps(out, sort_keys=True, indent=2))
