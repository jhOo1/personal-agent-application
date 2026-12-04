"""Serve either routed pipeline with one first-draw request/receipt callback."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE / "b2_packet_state_policy_v1"))
sys.path.insert(0, str(BASE / "b2_packet_writer_cross_v1"))
from generate import PROMPTS, check_capacity, core
from grounded_compact import generate_grounded
from rp_generator import aggregate
from serve import exchange, read_message, send
from task_dispatch import uses_specialist, writer_wire


def generate(task, sources, request):
    if not sources or not uses_specialist(task):
        return generate_grounded(task, sources, request)
    return generate_specialist(task, sources, request)


def generate_specialist(task, sources, request, *, defer_plan=False):
    public = core.public(task, sources)
    statuses = {}
    def ask(stage, wire):
        check_capacity(wire)
        receipt = request(stage, wire)
        status = receipt["status"]
        if status == "OK" and (not isinstance(receipt.get("answer"), str) or not receipt["answer"].strip()):
            raise ValueError(f"Empty successful response at {stage}")
        statuses[stage] = status
        return receipt

    def read_ranks(stage):
        r = ask(stage, core.text_request(PROMPTS[stage], public.payload()))
        if r["status"] == "OK":
            try:
                value = core.parse_object(r["answer"])
                core.rankings(public, value)
                return value
            except (TypeError, KeyError, ValueError):
                statuses[stage] = "INVALID_FULL_RANK"
        return None

    def control(stage, prompt, payload, parser, fallback):
        r = ask(stage, core.text_request(PROMPTS[prompt], payload, cap=4096))
        if r["status"] == "OK":
            try:
                return parser(r["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                statuses[stage] = "INVALID_CONTROL"
        return fallback

    ipe = read_ranks("IPE")
    if ipe is None:
        return {"action":"MISSING","status":statuses["IPE"],"answer":None,"statuses":statuses}
    native_sources, intents = [], "None"
    packet = None
    if any(order.startswith("C") for order in core.rankings(public, ipe).values()):
        plan = None if defer_plan else control("ExtensionPlan","plan",{"task":task},core.task_plan,None)
        lanes = control("ExtensionRoute","route",{"task":task,"history":sources},core.route,core.LANES)
        state = core.initial_state(lanes)
        if state:
            r = ask("PacketPreparation",core.generalist_request(task,sources,state,1,len(state)))
            state, _ = core.updated_state(task,sources,state,r)
        packet, _ = core.generalist_packet(task,sources,plan,state)
        if defer_plan and packet["history"]:
            plan = control("ExtensionPlan", "plan", {"task": task}, core.task_plan, None)
            packet, _ = core.generalist_packet(task, sources, plan, state)
        if not packet["history"]:
            mle = read_ranks("MLE")
            if mle is None:
                return {"action":"MISSING","status":statuses["MLE"],"answer":None,"statuses":statuses}
            native_sources = [s["text"] for s in sources]
            # PublicTask has a constant empty uid; never inject the archived row ID.
            intents = "".join(r["policy"] for r in aggregate(public,mle,ipe))
    if packet and packet["history"]:
        action, wire = "SPECIALIST_COMPACT", writer_wire(packet)
    else:
        action = "NATIVE_OPEN" if native_sources else "NATIVE_EMPTY"
        text = core.render(PROMPTS["empty_writer"],{"QUESTION":task["query"],
                           "PERSONAS":json.dumps(native_sources,ensure_ascii=False),"INTENTS":intents})
        wire = core.text_request("You are a helpful assistant",text,cap=4096)
    r = ask("Writer",wire)
    return {"action":action,"status":r["status"],"answer":r["answer"] if r["status"]=="OK" else None,
            "statuses":statuses}


if __name__ == "__main__":
    data = read_message()
    if set(data) != {"task","sources"}:
        raise ValueError("Expected only the task and fixed sources")
    send({"result":generate(data["task"],data["sources"],exchange)})
