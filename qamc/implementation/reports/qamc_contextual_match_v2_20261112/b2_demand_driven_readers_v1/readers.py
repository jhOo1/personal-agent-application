"""Generate one answer with a deferred task plan and an explicit reader schedule."""
from pathlib import Path
import sys

PLAN = Path(__file__).resolve().parent.parent / "b2_demand_driven_plan_v1"
sys.path.insert(0, str(PLAN))
import deferred

core = deferred.core
PROMPTS = deferred.PROMPTS


def reader_decision(first, task, reader_input, ask):
    """Return KEEP, CLOSE or the first observed failure. Raw rankings stay strict."""
    second = "MLE" if first == "IPE" else "IPE"
    for stage in (first, second):
        receipt = ask(stage, core.text_request(PROMPTS[stage], reader_input))
        if receipt["status"] != "OK":
            return "MISSING", receipt["status"]
        try:
            ranks = core.rankings(task, core.parse_object(receipt["answer"]))
        except (AttributeError, KeyError, TypeError, ValueError):
            return "MISSING", "INVALID_FULL_RANK"
        if any(order.startswith("C") for order in ranks.values()):
            return "KEEP", "OK"
    return "CLOSE", "OK"


def generate(task, sources, request, *, first="IPE"):
    """Choose one fixed reader order at deployment configuration time."""
    if first not in ("IPE", "MLE"):
        raise ValueError("First reader must be IPE or MLE")
    evidence = core.public(task, sources)
    reader_input = evidence.payload()
    plan_wire = core.text_request(PROMPTS["plan"], {"task":task}, cap=4096)
    deferred.check_capacity(plan_wire)
    statuses = {}

    def ask(stage, wire):
        if wire["model"] != "qwen3.8-flash":
            raise ValueError("Unexpected generation model")
        deferred.check_capacity(wire)
        receipt = request(stage, wire)
        if receipt["status"] == "OK" and (not isinstance(receipt.get("answer"), str) or not receipt["answer"].strip()):
            if stage in ("IPE", "MLE"):
                receipt = {"status":"INVALID_FULL_RANK", "answer":None}
            else:
                raise ValueError(f"Invalid successful response for {stage}")
        statuses[stage] = receipt["status"]
        return receipt

    def control(stage, wire, parser, fallback):
        receipt = ask(stage, wire)
        if receipt["status"] == "OK":
            try:
                return parser(receipt["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                statuses[stage] = "INVALID_CONTROL"
        return fallback

    active = control("ExtensionRoute", core.text_request(PROMPTS["route"], {"task":task,"history":sources}, cap=4096),
                     core.route, core.LANES)
    state = core.initial_state(active if sources else ())
    lanes = {}
    if state:
        preparation = core.generalist_request(task,sources,state,1,len(state))
        state, lanes = core.updated_state(task,sources,state,ask("PacketPreparation",preparation))
    proposed, _ = core.generalist_packet(task,sources,None,state)
    orders = core.rankings(evidence,state["influence"]) if state.get("influence") else {}
    if core.candidates(task,sources,proposed,orders):
        packet, permissions = deferred.closed_packet(proposed), proposed
    else:
        chosen, _ = core.diet_candidates(proposed)
        packet = permissions = core.revise(core.modify(proposed,"MASK",chosen))

    action = "KEEP"
    if packet["uses"].get("influence",{}).get("hard_gate_open") is True and packet["history"]:
        action, status = reader_decision(first,evidence,reader_input,ask)
        if action == "MISSING":
            return {"action":action,"status":status,"answer":None,"statuses":statuses,"lanes":lanes}
        if action == "CLOSE":
            packet = deferred.closed_packet(packet)
    elif core.empty_terminal(packet):
        action = "EMPTY_NATIVE"

    if action == "EMPTY_NATIVE":
        payload = core.render(PROMPTS["empty_writer"],{"QUESTION":task["query"],"PERSONAS":"[]","INTENTS":"None"})
        writer = core.text_request("You are a helpful assistant",payload,cap=4096)
    else:
        plan = control("ExtensionPlan",plan_wire,core.task_plan,None)
        writer = core.text_request(PROMPTS["writer"],{**packet,"task_expert":plan},cap=8192)
    reply = ask("Writer",writer)
    answer = core.guarded_delivery(reply["answer"],permissions,sources) if reply["status"] == "OK" else None
    return {"action":action,"status":reply["status"],"answer":answer,"statuses":statuses,"lanes":lanes}
