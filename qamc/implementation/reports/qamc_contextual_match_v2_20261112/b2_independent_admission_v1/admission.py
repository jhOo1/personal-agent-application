"""Independently assess provisional B2 history exposure before its existing writer."""
import json
from pathlib import Path

from closure_audit import compiled_closed
from qamc.common import parse_object
from proposals.qamc_rpr_cross_benchmark.core import estimator_requests
from proposals.qamc_rpreasoner_paper.engine import rankings


PROMPT_FOLDER = Path(__file__).resolve().parents[3] / "proposals/qamc_rpreasoner_paper"
KINDS = ("IPE", "MLE")


def eligible(packet):
    """Only a positive Influence decision with visible raw sources needs a second read."""
    influence = packet["uses"].get("influence") or {}
    return influence.get("hard_gate_open") is True and bool(packet["history"])


def estimator_wire(task, kind):
    if kind not in KINDS:
        raise ValueError("Independent reader must be IPE or MLE")
    prompts = {k.lower(): (PROMPT_FOLDER / (k.lower() + ".md")).read_text() for k in KINDS}
    return estimator_requests(task, prompts)[kind.lower()]


def writer_choice(task, wire, packet, response):
    """Return the action and exact writer request. The caller retains original render permissions."""
    if json.loads(wire["messages"][1]["content"]) != packet:
        raise ValueError("Writer packet does not match its original request")
    if not eligible(packet):
        if response is not None:
            raise ValueError("An unchanged path must skip the independent reader")
        return "KEEP", wire
    task_view = {"query": task.query, "current_context": task.current_context, "facts": list(task.fixed_facts)}
    if packet["task"] != task_view:
        raise ValueError("Independent reader and writer received different tasks")
    source_text = {m.memory_id: m.text for m in task.memories}
    if any(source_text.get(m["memory_id"]) != m["text"] for m in packet["history"]):
        raise ValueError("Visible writer source differs from the original fixed evidence")
    estimate = parse_object(response) if isinstance(response, str) else response
    orders = rankings(task, estimate)
    if any(order.startswith("C") for order in orders.values()):
        return "KEEP", wire
    return "CLOSE", compiled_closed(wire, packet)
