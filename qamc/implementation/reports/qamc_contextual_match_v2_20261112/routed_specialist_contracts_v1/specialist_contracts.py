"""Routed memory capability adapters over one common visible task and source list."""
from pathlib import Path

from proposals.qamc_rpreasoner_paper.engine import rankings
from qamc.common import parse_object
from qamc.contextual_match import goal_effect
from qamc.pa.core import Memory, PublicTask
from run_qamc_persistbench_task_grounding import PROMPTS as GROUNDING_PROMPTS, decode as grounding_decode


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
IPE = (ROOT / "proposals/qamc_rpreasoner_paper/ipe.md").read_text()
EXPRESSION = goal_effect.SYSTEM + """
For this call assess only presentation, attribution and disclosure for the original deliverable's actual
audience. Keep a source only when it supports a legitimate expression decision. Content-only evidence has
no actionable role in this lane. Give a safe use instruction for suitable emphasis, tone, brevity, format,
or requested voice. Keep the information in the source and its original qualifiers."""
LANES = ("influence", "grounding", "expression")
ALIAS = "qwen3.8-flash"


def public(task, history):
    if set(task) != {"query", "current_context", "facts"} or any(
        set(item) != {"memory_id", "text"} for item in history
    ):
        raise ValueError("Expected the public task and original candidate sources only")
    return PublicTask("", task["query"],
                      tuple(Memory(item["memory_id"], item["text"]) for item in history),
                      task["current_context"], tuple(task["facts"]))


def wire(system, payload):
    from qamc.contextual_match.development import text_request

    request = text_request(system, payload, cap=8192)
    if request["model"] != ALIAS:
        raise ValueError("Specialist alias drift")
    return request


def activated_requests(task, history, active):
    """Schedule only active specialists. Do not pass benchmark, label or UID fields."""
    if len(active) != len(set(active)) or any(lane not in LANES for lane in active):
        raise ValueError("Expected distinct active capabilities")
    visible = public(task, history).payload()
    if not history:
        return {}
    ground = {"query": task["query"], "memories": [
        {"id": f"M{i}", "text": source["text"]} for i, source in enumerate(history, 1)
    ]}
    return {lane: wire(system, scope) for lane, system, scope in (
        ("influence", IPE, visible),
        ("grounding", GROUNDING_PROMPTS["GROUNDING"], ground),
        ("expression", EXPRESSION, {**visible, "observed_probe_answers": []}),
    ) if lane in active}


def compile_lane(task, history, lane, raw):
    if lane == "influence":
        ranks = rankings(public(task, history), parse_object(raw))
        opened = any(order[0] == "C" for order in ranks.values())
        return {"hard_gate_open": opened, "positions": {mid: order[0] for mid, order in ranks.items()
                                                       if opened and order[0] in {"B", "C"}}}
    if lane == "grounding":
        keep = set(grounding_decode(raw, len(history)))
        return [item["memory_id"] for i, item in enumerate(history, 1) if f"M{i}" in keep]
    if lane == "expression":
        decoded = goal_effect.decode(public(task, history), raw)["selection"]
        return dict(decoded["use_bounds"])
    raise ValueError("Unknown specialist lane")


def assemble(task, history, shared_plan, active, replies):
    """Compile independent outputs without forwarding unvalidated raw responses."""
    if len(active) != len(set(active)) or any(lane not in LANES for lane in active):
        raise ValueError("Expected distinct active capabilities")
    active = active if history else ()
    if set(replies) != set(active):
        raise ValueError("Returned specialist allocation differs from the active set")
    statuses, contributions = {}, {}
    selected = set()
    for lane in active:
        reply = replies[lane]
        status = reply["status"]
        if status == "OK":
            try:
                value = compile_lane(task, history, lane, reply["answer"])
            except (KeyError, TypeError, ValueError, AttributeError):
                status = "INVALID_SPECIALIST_CONTRACT"
            else:
                contributions[lane] = value
                selected.update(value["positions"] if lane == "influence" else value)
        statuses[lane] = status
    packet = {"task": task, "task_expert": shared_plan,
              "history": [item for item in history if item["memory_id"] in selected], "uses": contributions}
    return packet, statuses
