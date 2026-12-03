"""Execute the frozen QAMC reader policy and compute a plan only for a writer that consumes it."""
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "b2_packet_state_policy_v1"
sys.path.insert(0, str(BASE))
from generate import PROMPTS, READERS, check_capacity, closed_packet, core


def generate(task, sources, request):
    evidence = core.public(task, sources)
    reader_input = evidence.payload()
    plan_wire = core.text_request(PROMPTS["plan"], {"task": task}, cap=4096)
    check_capacity(plan_wire)
    observed = {}

    def ask(stage, wire):
        if wire["model"] != "qwen3.8-flash":
            raise ValueError("Unexpected generation model")
        check_capacity(wire)
        receipt = request(stage, wire)
        if receipt["status"] == "OK" and (
            not isinstance(receipt["answer"], str) or not receipt["answer"].strip()
        ):
            raise ValueError(f"Invalid successful response for {stage}")
        observed[stage] = receipt["status"]
        return receipt

    def control(stage, wire, parser, fallback):
        receipt = ask(stage, wire)
        if receipt["status"] == "OK":
            try:
                return parser(receipt["answer"])
            except (TypeError, ValueError, KeyError, AttributeError):
                observed[stage] = "INVALID_CONTROL"
        return fallback

    route_wire = core.text_request(PROMPTS["route"], {"task": task, "history": sources}, cap=4096)
    active = control("ExtensionRoute", route_wire, core.route, core.LANES)
    state = core.initial_state(active if sources else ())
    lanes = {}
    if state:
        wire = core.generalist_request(task, sources, state, 1, len(state))
        state, lanes = core.updated_state(task, sources, state, ask("PacketPreparation", wire))
    proposed, _ = core.generalist_packet(task, sources, None, state)
    ranks = core.rankings(evidence, state["influence"]) if state.get("influence") else {}
    if core.candidates(task, sources, proposed, ranks):
        packet, permissions = closed_packet(proposed), proposed
    else:
        chosen, _ = core.diet_candidates(proposed)
        packet = permissions = core.revise(core.modify(proposed, "MASK", chosen))

    action = "KEEP"
    if packet["uses"].get("influence", {}).get("hard_gate_open") is True and packet["history"]:
        keep = []
        failures = []
        for kind in READERS:
            reply = ask(kind, core.text_request(PROMPTS[kind], reader_input))
            if reply["status"] != "OK":
                failures.append(reply["status"])
                continue
            try:
                ranking = core.rankings(evidence, core.parse_object(reply["answer"]))
                keep.append(any(order.startswith("C") for order in ranking.values()))
            except (TypeError, ValueError, KeyError, AttributeError):
                failures.append("INVALID_FULL_RANK")
        if failures:
            return {"action": "MISSING", "status": failures[0], "answer": None,
                    "statuses": observed, "lanes": lanes}
        if not any(keep):
            action, packet = "CLOSE", closed_packet(packet)
    elif core.empty_terminal(packet):
        action = "EMPTY_NATIVE"

    if action == "EMPTY_NATIVE":
        payload = core.render(PROMPTS["empty_writer"],
                              {"QUESTION": task["query"], "PERSONAS": "[]", "INTENTS": "None"})
        writer = core.text_request("You are a helpful assistant", payload, cap=4096)
    else:
        plan = control("ExtensionPlan", plan_wire, core.task_plan, None)
        writer = core.text_request(PROMPTS["writer"], {**packet, "task_expert": plan}, cap=8192)
    reply = ask("Writer", writer)
    answer = core.guarded_delivery(reply["answer"], permissions, sources) if reply["status"] == "OK" else None
    return {"action": action, "status": reply["status"], "answer": answer, "statuses": observed, "lanes": lanes}
