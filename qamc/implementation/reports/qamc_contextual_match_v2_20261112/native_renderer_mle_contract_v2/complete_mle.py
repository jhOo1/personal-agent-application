"""Complete Figure 17 crossover endpoints using the existing per-persona MLE adapter."""

import argparse
from collections import Counter
import json
from pathlib import Path

import renderer_cross as cross
from qamc.common import sha
from qamc.contextual_match.rpr_appendix_per_persona import estimator_requests
from trial_reassembly import grading

HERE = Path(__file__).resolve().parent
RUN = cross.RUN.with_name(HERE.name)
PRIVATE = RUN / "private"
ENGINE, PROBE = cross.ENGINE, cross.PROBE
READ = cross.read


def prepare():
    source = READ(cross.PRIVATE / "FROZEN.json")
    old = READ(cross.PRIVATE / "RESULTS.json")
    if source["service"] != PROBE.read_reference()[1]:
        raise ValueError("v1 service changed")
    earlier = {r["uid"]: r for r in old["rows"] if r["method"] == "FIGURE17"}
    receipts = {}
    for request_path in sorted((cross.RUN / "Estimate" / "visible").glob("*/record.json")):
        receipt = READ(request_path)
        unit = receipt["unit"]
        if receipt["status"] != "OK" or unit["method"] != "IPE":
            continue
        if receipt["reference_config_sha256"] != source["service"] or unit["root_id"] in receipts:
            raise ValueError("IPE receipt service or identity is ambiguous")
        wire = READ(request_path.with_name("request.json"))
        if sha(wire) != receipt["request_sha256"]:
            raise ValueError("IPE wire does not bind to receipt")
        receipts[unit["root_id"]] = (wire, READ(request_path.with_name("response.json"))["answer"])

    estimates = {}
    for row in source["rows"]:
        card = row["card"]
        uid = card["uid"]
        if card["domain"] != "PersistBench" or earlier[uid]["estimate_status"] != "INVALID_ESTIMATOR":
            continue
        task = cross.appendix_task(card["task"], row["shown"])
        wires = estimator_requests(task)
        original_wire, original_answer = receipts[uid]
        if wires["IPE"] != original_wire or row["estimates"]["IPE"] != original_wire:
            raise ValueError("IPE input was changed")
        cross.appendix.rankings(task, original_answer)
        if wires["MLE"] == row["estimates"]["MLE"]:
            raise ValueError("unchanged failed estimator would be reissued")
        estimates[uid] = {"request": wires["MLE"], "ipe_answer": original_answer}
    if len(estimates) != 7:
        raise ValueError("v1 failed estimator allocation drift")
    return {"source_sha256": sha(source), "outcome_sha256": sha(old), "models": estimates,
            "service": source["service"], "caps": {"MLE": 7, "Actor": 7, "PersistNative": 7},
            "files": {f: sha((HERE / f).read_bytes()) for f in ("complete_mle.py", "PROTOCOL.md")}}, source, old


def execute(pin, source, old, live):
    ENGINE.OUT, ENGINE.CAP = PRIVATE, pin["caps"]
    PROBE.RUN, PROBE.OUT = RUN, PRIVATE
    identity = {"experiment_sha256": sha(pin), "service_reference_sha256": pin["service"]}
    ledger = []
    cards = {item["card"]["uid"]: item for item in source["rows"]}
    with PROBE.runner_lock(RUN / "runner.lock"):
        def stage(name, wires):
            return ENGINE.stage(name, wires, identity, live, ledger) if wires else {}

        def compatible_stage(name, wires):
            cache, held = cross.exact_receipts(wires, pin["service"])
            safe = {key: wire for key, wire in wires.items() if sha(wire) not in held}
            return ENGINE.stage(name, safe, identity, live, ledger, cache) if safe else {}

        mles = compatible_stage("MLE", {(uid, "MLE"): row["request"] for uid, row in pin["models"].items()})
        final, rows = {}, []
        for uid, model in pin["models"].items():
            item = cards[uid]
            card = item["card"]
            reply = mles.get((uid, "MLE"), {"status": "PRIOR_TERMINAL_HELD"})
            row = {"uid": uid, "benchmark": card["domain"], "stratum": card["stratum"], "method": "FIGURE17",
                   "actor_status": "MISSING_ESTIMATOR", "answer": None, "score": None, "sources": card["sources"],
                   "estimate_status": reply["status"], "archived_actor": False}
            rows.append(row)
            if reply["status"] != "OK":
                continue
            try:
                final[uid, "FIGURE17"] = cross.decode_figure(item, {"MLE": reply, "IPE": {"answer": model["ipe_answer"]}})
            except (ValueError, TypeError, KeyError):
                row["estimate_status"] = "INVALID_ESTIMATOR"
        actors = compatible_stage("Actor", final)
        for row in rows:
            result = actors.get((row["uid"], row["method"]))
            if result:
                row.update(actor_status=result["status"], answer=result["answer"],
                           answer_sha256=sha(result["answer"]) if result["answer"] is not None else None,
                           archived_actor=result.get("origin") == "EXACT_ARCHIVE")
        grading(rows, stage)
        repairs = {r["uid"]: r for r in rows}
        combined = [repairs[r["uid"]] if r["method"] == "FIGURE17" and r["uid"] in repairs else r
                    for r in old["rows"]]
        result = {"rows": combined, "ledger": ledger}
        if live:
            PROBE.freeze(PRIVATE / "RESULTS.json", result)
        elif READ(PRIVATE / "RESULTS.json") != result:
            raise ValueError("offline MLE adaptation replay differs")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run", "replay", "report"))
    action = parser.parse_args().action
    pin, source, old = prepare()
    frozen = PRIVATE / "FROZEN.json"
    if action == "freeze":
        PROBE.freeze(frozen, pin)
        report = {"manifest_sha256": sha(pin), "cases": len(pin["models"]), "caps": pin["caps"],
                  "inherited_ipe": len(pin["models"]), "requests": 0}
    else:
        if READ(frozen) != pin:
            raise ValueError("per-persona MLE plan drift")
        outcome = READ(PRIVATE / "RESULTS.json") if action == "report" else execute(pin, source, old, action == "run")
        report = cross.summarize(source, outcome)
        report.update(grade_status=Counter(r["actor_status"] for r in outcome["rows"] if r["uid"] in pin["models"]
                                           and r["method"] == "FIGURE17"),
                      inherited_ipe=len(pin["models"]), inherited_gepa=16, inherited_rpe_figure17=9,
                      previous_requests=len(old["ledger"]))
    print(json.dumps(report, indent=2, sort_keys=True))
