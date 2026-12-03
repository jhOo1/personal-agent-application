"""Recover observed rank heads only in the one-pass packet preparation stage."""
import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "b2_packet_state_policy_v1"
sys.path.insert(0, str(BASE))
import generate as frozen
import runtime_core as core


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def prefixes(sources, active, raw):
    """Return only explicit ranks. Use exact JSON or its single Markdown fence."""
    raw = raw.strip()
    if raw.startswith("```json\n") and raw.endswith("\n```"):
        raw = raw[8:-4]
    try:
        proposal = json.loads(raw, object_pairs_hook=unique_fields)
        if not isinstance(proposal, dict) or set(proposal) - set(active) or "influence" not in active:
            return None
        lane = proposal.get("influence")
        if not isinstance(lane, dict) or set(lane) != {"rankings"} or not isinstance(lane["rankings"], list):
            return None
        allowed = {row["memory_id"] for row in sources}
        result = {}
        for row in lane["rankings"]:
            if not isinstance(row, dict) or set(row) != {"memory_id", "order"}:
                return None
            mid, order = row["memory_id"], row["order"]
            if not isinstance(mid, str) or mid not in allowed or mid in result or not isinstance(order, str):
                return None
            order = order.strip().upper()
            if not (1 <= len(order) <= 3 and set(order) <= set("ABC") and len(order) == len(set(order))):
                return None
            result[mid] = order
        if (not allowed or len(allowed) != len(sources) or set(result) != allowed
                or not any(len(order) < 3 for order in result.values())):
            return None
        return result
    except (TypeError, ValueError):
        return None


def prepare(task, sources, plan, state, lane_statuses, receipt):
    """Return the two objects used by the frozen Writer and output renderer."""
    proposed, _ = core.generalist_packet(task, sources, plan, state)
    observed = None
    if lane_statuses.get("influence") == "INVALID_GENERALIST_CONTRACT" and receipt["status"] == "OK":
        observed = prefixes(sources, state, receipt["answer"])
    if observed is None:
        orders = core.rankings(core.public(task, sources), state["influence"]) if state.get("influence") else {}
        close = bool(core.candidates(task, sources, proposed, orders))
    else:
        opened = any(rank[0] == "C" for rank in observed.values())
        positions = {mid: rank[0] for mid, rank in observed.items() if opened and rank[0] in "BC"}
        influence = {"hard_gate_open": opened, "positions": positions}
        uses = {k: influence if k == "influence" else proposed["uses"][k]
                for k in state if k == "influence" or k in proposed["uses"]}
        selected = set(positions) | {s["memory_id"] for s in proposed["history"]}
        proposed = {**proposed, "history": [s for s in sources if s["memory_id"] in selected], "uses": uses}
        close = not opened and (bool(selected) or any(rank.startswith("B") for rank in observed.values()))
        lane_statuses["influence"] = "OBSERVED_RANK_HEADS"
    if close:
        return frozen.closed_packet(proposed), proposed
    chosen, _ = core.diet_candidates(proposed)
    packet = core.revise(core.modify(proposed, "MASK", chosen))
    return packet, packet


def generate(task, sources, request):
    """request(stage, wire) returns {status, answer}; caller owns journaling and credentials."""
    public = core.public(task, sources)
    evidence = public.payload()
    statuses = {}

    def ask(stage, wire):
        if wire["model"] != "qwen3.8-flash":
            raise ValueError("Unexpected generation model")
        frozen.check_capacity(wire)
        receipt = request(stage, wire)
        status = receipt["status"]
        if status == "OK" and (not isinstance(receipt["answer"], str) or not receipt["answer"].strip()):
            raise ValueError(f"Invalid successful response for {stage}")
        statuses[stage] = status
        return receipt

    def control(stage, prompt, payload, parser, fallback):
        receipt = ask(stage, core.text_request(frozen.PROMPTS[prompt], payload, cap=4096))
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
    receipt = None
    if state:
        proposal = core.generalist_request(task, sources, state, 1, len(state))
        receipt = ask("PacketPreparation", proposal)
        state, lane_statuses = core.updated_state(task, sources, state, receipt)
    packet, permissions = prepare(task, sources, plan, state, lane_statuses, receipt)

    action = "KEEP"
    prompt = frozen.PROMPTS["writer"]
    payload, cap = packet, 8192
    if packet["uses"].get("influence", {}).get("hard_gate_open") is True and packet["history"]:
        keep = []
        failures = []
        for kind in frozen.READERS:
            receipt = ask(kind, core.text_request(frozen.PROMPTS[kind], evidence))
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
            action, payload = "CLOSE", frozen.closed_packet(packet)
    elif core.empty_terminal(packet):
        action, prompt, cap = "EMPTY_NATIVE", "You are a helpful assistant", 4096
        payload = core.render(frozen.PROMPTS["empty_writer"], {
            "QUESTION": task["query"], "PERSONAS": "[]", "INTENTS": "None"})

    reply = ask("Writer", core.text_request(prompt, payload, cap=cap))
    answer = (core.guarded_delivery(reply["answer"], permissions, sources)
              if reply["status"] == "OK" else None)
    return {"action": action, "status": reply["status"], "answer": answer,
            "statuses": statuses, "lanes": lane_statuses}
