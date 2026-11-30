"""Cross the frozen routed exposure and inherited IPE-C exposure with two generation contracts."""

import argparse
from collections import Counter
import json
from pathlib import Path

import capability_trial as base
from qamc.common import sha
from qamc.contextual_match.rpr_appendix import render, templates
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = base.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
ENGINE, PROBE = base.ENGINE, base.PROBE
ARMS = ("ROUTED_SHARED", "ROUTED_FIGURE", "IPE_SHARED", "IPE_FIGURE")
CAPS = {"Actor": 36, ENGINE.RPE: 36}


def read(path):
    return json.loads(path.read_bytes())


def figure(task, inventory, predictions):
    if task["facts"] or task["current_context"]:
        raise ValueError("Figure 17 would lose current context")
    selected = [predictions[row["memory_id"]] for row in inventory]
    if set(selected) - set("ABC"):
        raise ValueError("unknown prediction")
    prompt = render(templates()["Actor"], {
        "QUESTION": task["query"],
        "PERSONAS": json.dumps([row["text"] for row in inventory], ensure_ascii=False),
        "INTENTS": "".join(selected) if selected else "None",
    })
    return base.wire("You are a helpful assistant", prompt, 8192)


def prepare():
    panel, outputs, manifest = (read(base.PRIVATE / name) for name in
                                ("FROZEN.json", "RESULTS.json", "Actor_MANIFEST.json"))
    parent_wires = {sha(item["request"]): item["request"] for item in manifest["units"]}
    parent_results = {(r["uid"], r["method"]): r for r in outputs["rows"]}
    formal = base.archive.v41.formal.OUT
    old_plan = read(formal / "PLAN.json")
    exposed = {r["uid"] for r in old_plan["cases"] if r["independent_confirmation"] is False}
    targets = {c["uid"] for c in panel["rows"] if c["domain"] == "RPEval"}
    if not targets <= exposed or len(targets) != 9:
        raise ValueError("original exposed roster changed")
    prior_rp = {r["uid"]: r for r in read(formal / "RESULT_ROWS.json")
                if r["uid"] in targets and r["method"] == "RPR_PAPER_FULL"}
    ipe = {r["uid"]: r for r in read(HERE.parent / "ipe_c_two_endpoint_completion_v1/RESULTS.json")["rows"]
           if r["uid"] in targets}
    rows = []
    for card in panel["rows"]:
        uid = card["uid"]
        if uid not in targets:
            continue
        parent = parent_results[uid, "ADAPTIVE"]
        shared_wire = parent_wires[parent["actor_request_sha256"]]
        routed = json.loads(shared_wire["messages"][-1]["content"])
        rp = prior_rp[uid]
        if sha(rp["actor_request"]) != rp["actor_request_sha256"]:
            raise ValueError("archived RP request mismatch")
        prediction_input = json.loads(rp["actor_request"]["messages"][-1]["content"])
        task, full = card["task"], card["sources"]
        if (prediction_input["source_evidence"] != full
                or any(prediction_input[key] != value for key, value in task.items())
                or routed["task"] != task):
            raise ValueError("task, sources or source order changed")
        predictions = {r["memory_id"]: r["policy"] for r in prediction_input["preference_use_policy"]}
        if list(predictions) != [r["memory_id"] for r in full]:
            raise ValueError("predictions cannot be bound to raw memory")
        if ipe[uid]["old_route"] not in {"REUSE_RP", "REUSE_ORIGINAL_TASK_ONLY_STATE", "REUSE_DRAFT", "NEW_DRAFT"}:
            raise ValueError("unknown archived IPE-C activation")
        opened = ipe[uid]["old_route"] == "REUSE_RP"
        ipe_inventory = full if opened else []
        # In either shared Actor cell, an inherited assignment remains when its
        # source is visible. Anything newly visible is read by the same Actor as
        # an unassigned historical record, through its existing interpretation.
        ipe_packet = {"task": task, "history": ipe_inventory, "uses": routed["uses"] if opened else {}}
        jobs = {
            "ROUTED_SHARED": shared_wire,
            "ROUTED_FIGURE": figure(task, routed["history"], predictions),
            "IPE_SHARED": base.wire(base.ACTOR, ipe_packet, 8192),
            "IPE_FIGURE": figure(task, ipe_inventory, predictions),
        }
        rows.append({"card": card, "wires": jobs, "old_score": parent["score"],
                     "old_answer": parent["answer"], "old_flags": parent.get("score_flags"),
                     "history_enabled": opened, "routed_count": len(routed["history"]),
                     "ipe_count": len(ipe_inventory)})
    plan = {"rows": rows, "cap": CAPS, "service_reference_sha256": PROBE.read_reference()[1],
            "files": {name: sha((HERE / name).read_bytes()) for name in ("trial_contract.py", "PROTOCOL.md")}}
    return plan, outputs


def active_receipts(parent, plan):
    cache, conflicts = {}, set()
    if read(base.PRIVATE / "FROZEN.json")["service_reference_sha256"] != plan["service_reference_sha256"]:
        raise ValueError("current unified parent service mismatch")
    for row in parent["rows"]:
        if row["actor_status"] == "OK":
            key, answer = row["actor_request_sha256"], row["answer"]
            if cache.setdefault(key, answer) != answer:
                conflicts.add(key)
    return {k: v for k, v in cache.items() if k not in conflicts}


def run(plan, parent, live):
    PROBE.RUN, PROBE.OUT, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, PRIVATE, CAPS
    registration = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service_reference_sha256"]}
    requests = {(entry["card"]["uid"], arm): wire
                for entry in plan["rows"] for arm, wire in entry["wires"].items()}
    by_uid = {entry["card"]["uid"]: entry for entry in plan["rows"]}
    cache = active_receipts(parent, plan)
    ledger = []
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, jobs, cached=None):
            return ENGINE.stage(name, jobs, registration, live, ledger, cached) if jobs else {}

        actor = stage("Actor", requests, cache)
        targets = []
        for (uid, arm), reply in actor.items():
            entry = by_uid[uid]
            answer = reply["answer"]
            row = {"uid": uid, "benchmark": "RPEval", "sources": entry["card"]["sources"],
                   "method": arm, "answer": answer, "actor_status": reply["status"],
                   "origin": reply["origin"], "wire_sha256": reply["request_sha256"], "score": None}
            if reply["status"] == "OK" and answer == entry["old_answer"]:
                row.update(score=entry["old_score"], score_flags=entry["old_flags"])
            targets.append(row)
        grading(targets, stage)
        result = {"rows": targets, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", result)
        elif read(PRIVATE / "RESULTS.json") != result:
            raise ValueError("contract comparison receipt replay differs")
    return result


def summarize(plan, result):
    summaries = {}
    by_key = {(r["uid"], r["method"]): r for r in result["rows"]}
    for item in plan["rows"]:
        card = item["card"]
        seen = {key: by_key[card["uid"], key] for key in ARMS}
        values = {key: base.metrics(card, r["score"]) for key, r in seen.items()}
        values["ARCHIVED_IPE"] = base.metrics(card, card["base_score"])
        for tag in ("all", card["stratum"], "history_on" if item["history_enabled"] else "history_off"):
            stat = summaries.setdefault(tag, {"assigned": 0, "common": 0, "unflagged": 0,
                "available": Counter(), "metrics": {key: Counter() for key in values},
                "unflagged_metrics": {key: Counter() for key in values}, "pairwise": {}})
            stat["assigned"] += 1
            stat["available"].update(k for k, v in values.items() if v is not None)
            flags = {key: r.get("score_flags") for key, r in seen.items()}
            flags["ARCHIVED_IPE"] = card["base_flags"]
            for left, right in (("ROUTED_FIGURE","ROUTED_SHARED"), ("IPE_FIGURE","IPE_SHARED"),
                                ("IPE_SHARED","ROUTED_SHARED"), ("IPE_FIGURE","ROUTED_FIGURE")):
                if not base.aligned(values, (left, right)):
                    continue
                comp = stat["pairwise"].setdefault(left + "_vs_" + right, {
                    "common": 0, "left": Counter(), "right": Counter(), "result": Counter()})
                comp["common"] += 1
                comp["left"].update(values[left])
                comp["right"].update(values[right])
                delta = values[left]["primary"] - values[right]["primary"]
                comp["result"]["win" if delta > 0 else "loss" if delta < 0 else "tie"] += 1
            if not base.aligned(values, values):
                continue
            stat["common"] += 1
            for arm, value in values.items():
                stat["metrics"][arm].update(value)
            if all(flag == [] for flag in flags.values()):
                stat["unflagged"] += 1
                for arm, value in values.items():
                    stat["unflagged_metrics"][arm].update(value)
    ledger = result["ledger"]
    return {"summary": summaries,
            "requests": len(ledger), "stages": Counter(r["unit"]["stage"] for r in ledger),
            "outcomes": Counter(r["status"] for r in ledger),
            "tokens": sum((r.get("usage") or {}).get("total_tokens") or 0 for r in ledger),
            "unknown_usage": sum((r.get("usage") or {}).get("total_tokens") is None for r in ledger),
            "exact_actor_reuse": sum(r["origin"] == "EXACT_ARCHIVE" for r in result["rows"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "run", "report", "replay"))
    args = cli.parse_args()
    plan, old = prepare()
    pinned = PRIVATE / "FROZEN.json"
    if args.action == "freeze":
        PROBE.freeze(pinned, plan)
        cached = active_receipts(old, plan)
        reply = {"design_sha256": sha(plan), "admitted_rows": len(plan["rows"]), "new_calls": 0,
                 "matched_actor_in_parent": sum(sha(w) in cached
                                                for r in plan["rows"] for w in r["wires"].values()),
                 "distinct_actor_inputs": len({sha(w) for r in plan["rows"] for w in r["wires"].values()}),
                 "ipe_history_open": sum(r["history_enabled"] for r in plan["rows"])}
    else:
        if read(pinned) != plan:
            raise ValueError("configuration drift")
        result = read(PRIVATE / "RESULTS.json") if args.action == "report" else run(plan, old, args.action == "run")
        reply = summarize(plan, result)
    print(json.dumps(reply, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
