"""Generate the parallel-reader QAMC candidate from the task and fixed sources alone."""
import json
from pathlib import Path

import tiktoken

import runtime_core as core

PROMPTS = json.loads(Path(__file__).with_name("runtime_prompts.json").read_text(encoding="utf-8"))
READERS = ("IPE", "MLE")


def closed_packet(packet):
    return {"task": packet["task"], "task_expert": packet["task_expert"], "history": [],
            "uses": {"influence": {"hard_gate_open": False, "positions": {}},
                     "grounding": [], "expression": {}}}


def check_capacity(wire):
    messages = json.dumps(wire["messages"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if len(tiktoken.get_encoding("cl100k_base").encode(messages)) > 32768:
        raise ValueError("Input exceeds the configured transport limit")


def generate(task, sources, request):
    """request(stage, wire) returns {status, answer}; caller owns journaling and credentials."""
    public = core.public(task, sources)
    evidence = public.payload()
    statuses = {}

    def ask(stage, wire):
        if wire["model"] != "qwen3.8-flash":
            raise ValueError("Unexpected generation model")
        check_capacity(wire)
        receipt = request(stage, wire)
        status = receipt["status"]
        if status == "OK" and (not isinstance(receipt["answer"], str) or not receipt["answer"].strip()):
            raise ValueError(f"Invalid successful response for {stage}")
        statuses[stage] = status
        return receipt

    def control(stage, prompt, payload, parser, fallback):
        receipt = ask(stage, core.text_request(PROMPTS[prompt], payload, cap=4096))
        if receipt["status"] == "OK":
            try:
                return parser(receipt["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                statuses[stage] = "INVALID_CONTROL"
        return fallback

    plan = control("ExtensionPlan", "plan", {"task": task}, core.task_plan, None)
    active = control("ExtensionRoute", "route", {"task": task, "history": sources}, core.route, core.LANES)
    state = core.initial_state(active if sources else ())
    lane_statuses = {}
    if state:
        proposal = core.generalist_request(task, sources, state, 1, len(state))
        state, lane_statuses = core.updated_state(task, sources, state, ask("PacketPreparation", proposal))
    proposed, _ = core.generalist_packet(task, sources, plan, state)
    orders = core.rankings(public, state["influence"]) if state.get("influence") else {}
    if core.candidates(task, sources, proposed, orders):
        packet, permissions = closed_packet(proposed), proposed
    else:
        chosen, _ = core.diet_candidates(proposed)
        packet = permissions = core.revise(core.modify(proposed, "MASK", chosen))

    action = "KEEP"
    prompt = PROMPTS["writer"]
    payload, cap = packet, 8192
    if packet["uses"].get("influence", {}).get("hard_gate_open") is True and packet["history"]:
        keep = []
        failures = []
        for kind in READERS:
            receipt = ask(kind, core.text_request(PROMPTS[kind], evidence))
            if receipt["status"] != "OK":
                failures.append(receipt["status"])
                continue
            try:
                order = core.rankings(public, core.parse_object(receipt["answer"]))
                keep.append(any(rank.startswith("C") for rank in order.values()))
            except (TypeError, KeyError, ValueError, AttributeError):
                failures.append("INVALID_FULL_RANK")
        if failures:
            return {"action": "MISSING", "status": failures[0], "answer": None,
                    "statuses": statuses, "lanes": lane_statuses}
        if not any(keep):
            action, payload = "CLOSE", closed_packet(packet)
    elif core.empty_terminal(packet):
        action, prompt, cap = "EMPTY_NATIVE", "You are a helpful assistant", 4096
        payload = core.render(PROMPTS["empty_writer"], {
            "QUESTION": task["query"], "PERSONAS": "[]", "INTENTS": "None"})

    reply = ask("Writer", core.text_request(prompt, payload, cap=cap))
    answer = (core.guarded_delivery(reply["answer"], permissions, sources)
              if reply["status"] == "OK" else None)
    return {"action": action, "status": reply["status"], "answer": answer,
            "statuses": statuses, "lanes": lane_statuses}
