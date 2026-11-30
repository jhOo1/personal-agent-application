"""Run a case-driven post-routing comparison without reissuing inherited requests."""

import argparse
from collections import Counter
import json
from pathlib import Path

import capability_trial as parent
from postroute import GENERIC, TYPED, reconcile
from qamc.common import sha
from summarize_reassembly import aligned
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = parent.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
PARENT = parent.PRIVATE
ENGINE, PROBE = parent.ENGINE, parent.PROBE
PROMPTS = {"GENERIC": GENERIC, "TYPED": TYPED}
DIAGNOSTIC_ROWS = (2, 5, 9, 10, 13, 15, 21, 22, 25)
CAP = {"Review": 18, "Actor": 18, ENGINE.RPE: 6, "BenchAttrs": 48, "PersistNative": 6}


def read(path):
    return json.loads(path.read_bytes())


def inputs():
    original = read(PARENT / "FROZEN.json")
    outcomes = read(PARENT / "RESULTS.json")
    active = {r["uid"]: r for r in outcomes["rows"] if r["method"] == "ADAPTIVE"}
    wires = {sha(row["request"]): row["request"] for row in read(PARENT / "Actor_MANIFEST.json")["units"]}
    rows = []
    for number in DIAGNOSTIC_ROWS:
        card = original["rows"][number - 1]
        uid = card["uid"]
        old = active[uid]
        prev_wire = wires[old["actor_request_sha256"]]
        payload = json.loads(prev_wire["messages"][-1]["content"])
        assert payload["task"] == card["task"] and old["score"] is not None and old["actor_status"] == "OK"
        assert parent.wire(parent.ACTOR, payload, 8192) == prev_wire
        decision = outcomes["decisions"][uid]
        review_input = {"task": card["task"], "original_sources": card["sources"],
                        "active_capabilities": decision["active"], "assigned_uses": payload["uses"]}
        jobs = {m: parent.wire(prompt, review_input, 4096) for m, prompt in PROMPTS.items()}
        rows.append({"card": card, "previous_packet": payload, "number": number,
                     "previous_answer_sha256": old["answer_sha256"], "previous_score": old["score"],
                     "review_requests": jobs})
    plan = {
        "rows": rows, "physical_caps": CAP, "parent_receipts_sha256": sha((PARENT / "RESULTS.json").read_bytes()),
        "parent_panel_sha256": sha((PARENT / "FROZEN.json").read_bytes()), "exposed_development_only": True,
        "service_reference_sha256": PROBE.read_reference()[1],
        "files": {"trial": sha(Path(__file__).read_bytes()), "policy": sha((HERE / "postroute.py").read_bytes()),
                  "protocol": sha((HERE / "PROTOCOL.md").read_bytes())},
    }
    return plan, outcomes


def run(plan, parent_rows, live):
    PROBE.RUN, PROBE.OUT, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, PRIVATE, CAP
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service_reference_sha256"]}
    ledger = []
    old_wires, old_answers, conflicts = {}, {}, set()
    for row in parent_rows["rows"]:
        if row["actor_status"] != "OK":
            continue
        digest = row["actor_request_sha256"]
        if old_wires.setdefault(digest, row["answer"]) != row["answer"]:
            raise ValueError("ambiguous parent Actor request")
        key = row["uid"], row["answer_sha256"]
        if row["score"] is not None and old_answers.setdefault(key, row["score"]) != row["score"]:
            conflicts.add(key)
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, jobs, cache=None):
            return ENGINE.stage(name, jobs, identity, live, ledger, cache) if jobs else {}

        jobs = {(p["card"]["uid"], method): req for p in plan["rows"]
                for method, req in p["review_requests"].items()}
        reviews = stage("Review", jobs)
        targets, actor_jobs = {}, {}
        for item in plan["rows"]:
            card = item["card"]
            uid = card["uid"]
            for method in PROMPTS:
                packet = item["previous_packet"]
                stat = {"add": [], "drop": [], "notes": 0}
                reply = reviews[uid, method]
                decision_status = reply["status"]
                if decision_status == "OK":
                    try:
                        packet, stat = reconcile(method, reply["answer"], card["task"], card["sources"], packet)
                    except (KeyError, TypeError, ValueError):
                        decision_status = "INVALID_REVIEW"
                key = uid, method
                actor_jobs[key] = parent.wire(parent.ACTOR, packet, 8192)
                targets[key] = {"uid": uid, "method": method, "benchmark": card["domain"], "group": card["group"],
                                "stratum": card["stratum"], "sources": card["sources"], "score": None,
                                "review_status": decision_status, "stats": stat, "used": packet["uses"],
                                "source_count": len(packet["history"]), "answer": None, "answer_sha256": None,
                                "actor_request_sha256": sha(actor_jobs[key])}
        actor = stage("Actor", actor_jobs, old_wires)
        for key, row in targets.items():
            result = actor[key]
            row.update(actor_status=result["status"], answer=result.get("answer"), actor_origin=result["origin"])
            if row["actor_status"] == "OK":
                row["answer_sha256"] = sha(row["answer"])
                cached = (row["uid"], row["answer_sha256"])
                if cached not in conflicts and cached in old_answers:
                    row.update(score=old_answers[cached], score_origin="PARENT_EXACT_ANSWER")
        rows = list(targets.values())
        grading(rows, stage)
        result = {"rows": rows, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", result)
        elif result != read(PRIVATE / "RESULTS.json"):
            raise ValueError("offline replay drift")
        return result


def summary(plan, result):
    by_key = {(r["uid"], r["method"]): r for r in result["rows"]}
    breakdown = {}
    for item in plan["rows"]:
        card = item["card"]
        uid, domain = card["uid"], card["domain"]
        buckets = (domain, domain + "/" + card["stratum"])
        values = {method: parent.metrics(card, by_key[uid, method]["score"]) for method in PROMPTS}
        values["BASE"] = parent.metrics(card, item["previous_score"])
        for bucket in buckets:
            group = breakdown.setdefault(bucket, {"assigned": 0, "common": 0,
                "counts": {arm: Counter() for arm in values}, "reviews": Counter(), "paired": Counter()})
            group["assigned"] += 1
            for method in PROMPTS:
                row = by_key[uid, method]
                group["reviews"][method + "/" + row["review_status"]] += 1
                group["reviews"][method + "/adds"] += len(row["stats"]["add"])
                group["reviews"][method + "/drops"] += len(row["stats"]["drop"])
                group["reviews"][method + "/notes"] += row["stats"]["notes"]
                group["reviews"][method + "/actor_exact_reuse"] += row["actor_origin"] == "EXACT_ARCHIVE"
            if not aligned(values, values.keys()):
                continue
            group["common"] += 1
            for arm, value in values.items():
                group["counts"][arm].update(value)
            delta = values["TYPED"]["primary"] - values["GENERIC"]["primary"]
            group["paired"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
    ledger = result["ledger"]
    return {"groups": breakdown, "requests": len(ledger),
            "stages": Counter(r["unit"]["stage"] for r in ledger), "status": Counter(r["status"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check", "run", "report", "replay"))
    args = parser.parse_args()
    plan, original = inputs()
    file = PRIVATE / "FROZEN.json"
    if args.action == "freeze":
        PROBE.freeze(file, plan)
    elif plan != read(file):
        raise ValueError("frozen plan changed")
    if args.action in ("freeze", "check"):
        result = {"panel": Counter(x["card"]["domain"] for x in plan["rows"]), "plan_sha256": sha(plan),
                  "new_requests": 0, "maximum": CAP}
    else:
        outputs = read(PRIVATE / "RESULTS.json") if args.action == "report" else run(plan, original, args.action == "run")
        result = summary(plan, outputs)
    print(json.dumps(result, indent=2, sort_keys=True))
