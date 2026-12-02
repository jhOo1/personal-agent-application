"""Run an archived generation control from the public task and its ordered sources."""
import argparse

import runtime_core as core
from generate import PROMPTS, check_capacity, closed_packet
from serve import exchange, read_message, send

PARENT = "GENERAL_ONE"
STATIC = "STATIC_ALL"


def generate_control(task, sources, request, method):
    if method not in (PARENT, STATIC):
        raise ValueError("Unknown generation control")
    public = core.public(task, sources)
    statuses = {}

    def ask(stage, wire):
        if wire["model"] != "qwen3.8-flash":
            raise ValueError("Unexpected generation model")
        check_capacity(wire)
        r = request(stage, wire)
        statuses[stage] = r["status"]
        if r["status"] == "OK" and (not isinstance(r["answer"], str) or not r["answer"].strip()):
            raise ValueError(f"Invalid successful response for {stage}")
        return r

    def control(stage, prompt, payload, parser, fallback):
        r = ask(stage, core.text_request(PROMPTS[prompt], payload, cap=4096))
        if r["status"] == "OK":
            try:
                return parser(r["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                statuses[stage] = "INVALID_CONTROL"
        return fallback

    plan = control("ExtensionPlan", "plan", {"task": task}, core.task_plan, None)
    active = core.LANES
    if method == PARENT:
        active = control("ExtensionRoute", "route", {"task": task, "history": sources}, core.route, core.LANES)
    state = core.initial_state(active if sources else ())
    lane_status = {}
    if state:
        proposal = core.generalist_request(task, sources, state, 1, len(state))
        state, lane_status = core.updated_state(task, sources, state, ask("PacketPreparation", proposal))
    proposed, _ = core.generalist_packet(task, sources, plan, state)
    order = core.rankings(public, state["influence"]) if state.get("influence") else {}
    if core.candidates(task, sources, proposed, order):
        writer_input, permissions = closed_packet(proposed), proposed
    else:
        chosen, _ = core.diet_candidates(proposed)
        writer_input = permissions = core.revise(core.modify(proposed, "MASK", chosen))
    reply = ask("Writer", core.text_request(PROMPTS["writer"], writer_input, cap=8192))
    answer = core.guarded_delivery(reply["answer"], permissions, sources) if reply["status"] == "OK" else None
    return {"status": reply["status"], "answer": answer, "statuses": statuses, "lanes": lane_status}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=(PARENT, STATIC))
    args = parser.parse_args()
    inputs = read_message()
    if set(inputs) != {"task", "sources"}:
        raise ValueError("Expected only the task and fixed sources")
    send({"result": generate_control(inputs["task"], inputs["sources"], exchange, args.method)})
