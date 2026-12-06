"""Bind the already admitted evidence at planning time, with a task-only paired control."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from alternative_writer import run

SYSTEM = """Plan a solution to the supplied task. Identify the deliverable, fixed requirements,
open decisions and checks for a usable answer. Use any supplied evidence only where it applies to
the actual decision and people. Record an applicable requirement as a concrete acceptance test
for an option. Keep choices open where the evidence only expresses a taste. Do not draft an answer.
Return only JSON with keys deliverable (string), requirements, open_decisions and delivery_checks
(lists of concise strings). Preserve uncertainty and do not infer current facts from a preference."""


def request(writer, arm):
    packet = json.loads(writer["messages"][1]["content"])
    payload = {"task": packet["task"]}
    if arm == "scoped":
        payload.update(history=packet["history"], uses=packet["uses"])
    return dict(writer, max_tokens=4096, messages=[dict(role="system", content=SYSTEM),
                dict(role="user", content=json.dumps(payload, ensure_ascii=False))])


def apply(writer, receipt, compiler):
    message = writer["messages"][1]
    packet = json.loads(message["content"])
    plan = None
    status = receipt["status"]
    if status == "OK":
        try:
            plan = compiler(receipt["answer"])
        except (ValueError, TypeError, KeyError):
            status = "INVALID"
    packet["task_expert"] = plan
    message["content"] = json.dumps(packet, ensure_ascii=False)
    return status


def generate(writer_template, exchange, compiler, *, expose=True):
    """Replace the provisional plan; upstream passes an admitted writer template."""
    writer = deepcopy(writer_template)
    arm = "scoped" if expose else "ordinary"
    receipt = exchange("Planner", request(writer, arm))
    plan_status = apply(writer, receipt, compiler)
    return {"plan_status": plan_status, "writer": exchange("Writer", writer)}


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), paired_planner=sys.modules[__name__], experiment="admitted_evidence_planner_v1")
