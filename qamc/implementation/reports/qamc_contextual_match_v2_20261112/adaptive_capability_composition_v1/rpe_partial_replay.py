"""Replay the settled RPEval stage from the active three-benchmark run, without dispatch."""

from collections import Counter
import json

from capability_trial import ENGINE, PROBE, RUN, PRIVATE, CAP, prepare_packets, summary
from compare_archive import reference_scores, summarize as compare_archive
from paired_diagnostics import diagnose
from qamc.common import sha
from trial_reassembly import grading


def read_partial():
    PROBE.RUN, PROBE.OUT, ENGINE.OUT, ENGINE.CAP = RUN, PRIVATE, PRIVATE, CAP
    plan = json.loads((PRIVATE / "FROZEN.json").read_text())
    ledger = []
    identity = {"experiment_sha256": sha(plan), "service_reference_sha256": plan["service_reference_sha256"]}

    def stage(name, jobs, cache=None):
        return ENGINE.stage(name, jobs, identity, False, ledger, cache) if jobs else {}

    choices, proposal_jobs = {}, {}
    # Use the frozen physical requests. Each shared control had one wire per case here.
    for name, jobs in (("Route", choices), ("Propose", proposal_jobs)):
        manifest = json.loads((PRIVATE / f"{name}_MANIFEST.json").read_text())
        for entry in manifest["units"]:
            unit = entry["unit"]
            jobs[unit["root_id"], unit["method"]] = entry["request"]
        if len(jobs) != len(plan["rows"]):
            raise ValueError(f"Unexpected shared-request count for {name}")
    choose = stage("Route", choices)
    propose = stage("Propose", proposal_jobs)
    decisions, jobs, targets = prepare_packets(plan, choose, propose)
    for key, reply in stage("Actor", jobs).items():
        row = targets[key]
        row.update(actor_status=reply["status"], answer=reply.get("answer"))
        if row["actor_status"] == "OK":
            row["answer_sha256"] = sha(row["answer"])
    cards = {r["uid"]: r for r in plan["rows"]}
    rpe = []
    for row in targets.values():
        if row["benchmark"] != "RPEval":
            continue
        card = cards[row["uid"]]
        if row["answer_sha256"] == card["base_answer_hash"]:
            row.update(score=card["base_score"], score_flags=card["base_flags"], score_origin="EXACT_SPECIALIST")
        rpe.append(row)
    grading(rpe, stage)
    rpe_plan = {"rows": [r for r in plan["rows"] if r["domain"] == "RPEval"]}
    result = {"rows": rpe, "ledger": ledger, "decisions": decisions}
    return rpe_plan, result


def replay():
    rpe_plan, result = read_partial()
    bridge = summary(rpe_plan, result)["groups"]
    diagnostics = diagnose(rpe_plan, result)
    external = compare_archive(rpe_plan, reference_scores(rpe_plan), result)
    return {"scope": "RPEval interim only", "model_requests": 0,
            "counts_from_saved_receipts": Counter(r["unit"]["stage"] for r in result["ledger"]),
            "groups": bridge, "diagnostics": diagnostics["groups"], "archive": external}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
