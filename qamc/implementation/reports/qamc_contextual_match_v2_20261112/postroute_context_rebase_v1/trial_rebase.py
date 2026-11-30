"""Run the generic and task-conditioned context controllers over archived routing."""

import argparse
from collections import Counter
import json
from pathlib import Path

import capability_trial as parent
from qamc.common import sha
from rebase_policy import PROMPTS, compile_context
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = parent.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
ENGINE, PROBE = parent.ENGINE, parent.PROBE
CAPS = {"Rebase": 52, "Actor": 52, ENGINE.RPE: 18, "BenchAttrs": 128, "PersistNative": 18}


def read(path):
    return json.loads(path.read_bytes())


def prepare():
    old = {name: read(parent.PRIVATE / f"{name}.json")
           for name in ("FROZEN", "RESULTS", "Actor_MANIFEST")}
    panel, result, manifest = (old[key] for key in ("FROZEN", "RESULTS", "Actor_MANIFEST"))
    service = PROBE.read_reference()[1]
    if panel["service_reference_sha256"] != service or not panel["exposed_development_only"]:
        raise ValueError("parent service or development scope drift")
    archived_routes = {r["uid"]: r for r in result["rows"] if r["method"] == "ADAPTIVE"}
    actor_wires = {sha(r["request"]): r["request"] for r in manifest["units"]}
    rows = []
    for card in panel["rows"]:
        uid = card["uid"]
        row = archived_routes[uid]
        previous = json.loads(actor_wires[row["actor_request_sha256"]]["messages"][1]["content"])
        if parent.wire(parent.ACTOR, previous, 8192) != actor_wires[row["actor_request_sha256"]]:
            raise ValueError("parent Actor wire drift")
        if previous["task"] != card["task"] or row["actor_status"] != "OK":
            raise ValueError("parent task drift or absent answer")
        proposal = result["decisions"][uid]
        payload = {"task": card["task"], "original_history": card["sources"],
                   "active_capabilities": proposal["active"], "current_assignments": previous["uses"],
                   "current_visible_ids": [r["memory_id"] for r in previous["history"]]}
        rows.append({"card": card, "previous": previous, "reference": row,
                     "plans": {name: parent.wire(prompt, payload, 4096) for name, prompt in PROMPTS.items()}})
    if Counter(r["card"]["domain"] for r in rows) != {"RPEval":9, "BenchPreS":8, "PersistBench":9}:
        raise ValueError("parent roster counts changed")
    return {"rows": rows, "caps": CAPS, "service_reference_sha256": service,
            "parent_digests": {name: sha(value) for name, value in old.items()},
            "files": {name: sha((HERE / name).read_bytes()) for name in
                      ("trial_rebase.py", "rebase_policy.py", "PROTOCOL.md")}}, result["rows"]


def index_archives(rows):
    actor, grades = {}, {}
    for row in rows:
        if row["actor_status"] != "OK":
            continue
        digest, answer = row["actor_request_sha256"], row["answer"]
        if actor.setdefault(digest, answer) != answer:
            raise ValueError("same parent wire has multiple successful answers")
        if row["score"] is not None:
            key = row["uid"], row["answer_sha256"]
            grade = (row["score"], row.get("score_flags"))
            if grades.setdefault(key, grade) != grade:
                grades[key] = None
    return actor, grades


def run(plan, archived, live):
    PROBE.RUN, PROBE.OUT, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, PRIVATE, CAPS
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service_reference_sha256"]}
    actor_cache, grade_cache = index_archives(archived)
    ledger = []
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, jobs, cache=None):
            return ENGINE.stage(name, jobs, identity, live, ledger, cache) if jobs else {}

        reviews = stage("Rebase", {(row["card"]["uid"], arm): wire for row in plan["rows"]
                                   for arm, wire in row["plans"].items()})
        actors, targets = {}, {}
        for row in plan["rows"]:
            card, previous = row["card"], row["previous"]
            uid = card["uid"]
            for arm in PROMPTS:
                key = uid, arm
                response = reviews[key]
                status, mode, context = response["status"], "FALLBACK_KEEP", previous
                if status == "OK":
                    try:
                        mode, context = compile_context(response["answer"], previous, card["sources"])
                    except (ValueError, TypeError, KeyError):
                        status = "INVALID_DECISION"
                wire = parent.wire(parent.ACTOR, context, 8192)
                actors[key] = wire
                targets[key] = {
                    "uid": uid, "method": arm, "benchmark": card["domain"], "stratum": card["stratum"],
                    "sources": card["sources"], "review_status": status, "mode": mode,
                    "after_ids": [x["memory_id"] for x in context["history"]],
                    "before_ids": [x["memory_id"] for x in previous["history"]],
                    "assignments_changed": context["uses"] != previous["uses"],
                    "actor_request_sha256": sha(wire), "score": None,
                }
        for key, receipt in stage("Actor", actors, actor_cache).items():
            row = targets[key]
            row.update(actor_status=receipt["status"], answer=receipt["answer"], actor_origin=receipt["origin"])
            if receipt["status"] == "OK":
                row["answer_sha256"] = sha(row["answer"])
                old_grade = grade_cache.get((row["uid"], row["answer_sha256"]))
                if old_grade is not None:
                    row["score"], row["score_flags"] = old_grade
        rows = list(targets.values())
        grading(rows, stage)
        result = {"rows": rows, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", result)
        elif result != read(PRIVATE / "RESULTS.json"):
            raise ValueError("receipt replay drift")
    return result


def summary(plan, result):
    by_key = {(r["uid"], r["method"]): r for r in result["rows"]}
    groups = {}
    for item in plan["rows"]:
        card = item["card"]
        uid, domain, prev = card["uid"], card["domain"], item["reference"]
        vals = {m: parent.metrics(card, by_key[uid, m]["score"]) for m in PROMPTS}
        vals["ADAPTIVE_V1"] = parent.metrics(card, prev["score"])
        vals["SPECIALIST"] = parent.metrics(card, card["base_score"])
        for name in (domain, domain + "/" + card["stratum"]):
            g = groups.setdefault(name, {"assigned": 0, "common": 0, "modes": Counter(),
                "coverage": Counter(), "counts": {m: Counter() for m in vals}, "pairs": {}})
            g["assigned"] += 1
            for arm in PROMPTS:
                row = by_key[uid, arm]
                g["modes"][arm + "/" + row["mode"]] += 1
                g["modes"][arm + "/changed_exposure"] += row["before_ids"] != row["after_ids"]
                g["modes"][arm + "/changed_assignments"] += row["assignments_changed"]
                g["modes"][arm + "/archived_actor"] += row["actor_origin"] == "EXACT_ARCHIVE"
            g["coverage"].update(k for k, v in vals.items() if v is not None)
            if parent.aligned(vals, vals.keys()):
                g["common"] += 1
                for arm, v in vals.items():
                    g["counts"][arm].update(v)
            for arm in ("GENERIC", "ADAPTIVE_V1", "SPECIALIST"):
                if not parent.aligned(vals, ("TCR", arm)):
                    continue
                pair = g["pairs"].setdefault(arm, {"roots": 0, "tcr": Counter(), "reference": Counter(),
                                                   "direction": Counter()})
                pair["roots"] += 1
                a, b = vals["TCR"], vals[arm]
                pair["tcr"].update(a)
                pair["reference"].update(b)
                diff = a["primary"] - b["primary"]
                pair["direction"]["win" if diff > 0 else "loss" if diff < 0 else "tie"] += 1
    ledger = result["ledger"]
    return {"groups": groups, "requests": len(ledger), "stages": Counter(r["unit"]["stage"] for r in ledger),
            "status": Counter(r["status"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = cli.parse_args().action
    plan, archive = prepare()
    pin = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(pin, plan)
        report = {"manifest": sha(plan), "new_calls": 0, "caps": CAPS,
                  "panel": Counter(r["card"]["domain"] for r in plan["rows"])}
    else:
        if read(pin) != plan:
            raise ValueError("frozen context-rebase request changed")
        evidence = read(PRIVATE / "RESULTS.json") if action == "report" else run(plan, archive, action == "run")
        report = summary(plan, evidence)
    print(json.dumps(report, sort_keys=True, indent=2))
