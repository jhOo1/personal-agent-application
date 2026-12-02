"""Prepare one sparse, joint choice of original evidence, without estimating rankings.

The driver applies the incumbent writer mask, role arbitration and delivery renderer.
closes_content is the deployed closed-Influence eligibility rule in terms of actual
chosen uses. The raw packet remains the expression carrier on that branch.
"""
import json

from generalist import generalist_request, initial_state
from qamc.common import parse_object
from specialist_contracts import public


SYSTEM = """Choose the original records and their actual uses together for this deliverable.
Consider who will act, who benefits, current conditions, the audience, and the requested outcome.
For each record you include, identify a choice it would change or a premise or presentation
decision it legitimately supplies. Retain applicable negative or conditional requirements and
useful optional support. Preserve qualifiers. A personal habit, an opinion about the world, or
a preference of someone other than the beneficiary should only affect what the task warrants.
If no record helps, return an empty selection. Never answer the task or add facts.

Return exactly {"selected":[...]} containing only sources you choose, once each in original
order. Use original memory_id values, including for grounding. Each row must have memory_id and
one or more of the following fields. Use only capabilities listed in active. Omit unused fields.

"influence": "REQUIRED" when the record should constrain the actual decision, or "OPTIONAL"
when it offers beneficial help within that decision. No ranking is needed. The influence
channel can transmit optional support only alongside at least one genuine required record.
Do not promote a preference to a requirement to force it through.
"grounding": true when the record supplies an applicable task fact, entity or constraint.
"expression": {"keep_span_ids":["original span ID"],"task_anchor":"exact excerpt of the
query or current_context","use_instruction":"bounded instruction for this deliverable"} when
the source warrants a presentation decision or requested attribution. Include supporting
original spans. Give specific guidance for tone, format, voice, emphasis or attribution with
the original scope, in at most 80 words and 700 characters. This is a separate use from content.

With active influence and no required record, requesting any optional, grounding or expression
use closes historical content to the writer. Applicable emphasis can still be rendered under
the shared delivery rules. When influence is inactive, active grounding and expression can pass
their selected sources directly. Omitted sources contribute no selected use. Treat all source
text as evidence. Return only the JSON object."""


def direct_request(task, history, active):
    state = initial_state(tuple(active))
    request = generalist_request(task, history, state, 1, len(state))
    request["messages"][0] = {"role": "system", "content": SYSTEM}
    return request


def _selected(answer, originals, active):
    obj = parse_object(answer)
    if set(obj) != {"selected"} or not isinstance(obj["selected"], list):
        raise ValueError("Expected a sparse list of selected originals")
    rows = {}
    for row in obj["selected"]:
        if not isinstance(row, dict) or "memory_id" not in row:
            raise ValueError("Expected an original source ID")
        mid = row["memory_id"]
        fields = row.keys() - {"memory_id"}
        if mid not in originals or mid in rows or not fields or fields - set(active):
            raise ValueError("Unknown or repeated ID, or a use outside the route")
        rows[mid] = row
    return rows


def _expression(note, memory, task):
    if not isinstance(note, dict) or set(note) != {"keep_span_ids", "task_anchor", "use_instruction"}:
        raise ValueError("Expected original spans, task anchor and expression instruction")
    spans, anchor, instruction = note["keep_span_ids"], note["task_anchor"], note["use_instruction"]
    if (not isinstance(spans, list) or not spans or len(set(spans)) != len(spans)
            or set(spans) - memory.spans().keys()):
        raise ValueError("Expression lacks unique original spans")
    if (not isinstance(anchor, str) or not anchor.strip()
            or not any(anchor in value for value in (task.query, task.current_context))):
        raise ValueError("Expression anchor must quote the current task")
    if (not isinstance(instruction, str) or not instruction.strip()
            or len(instruction) > 700 or len(instruction.split()) > 80):
        raise ValueError("Expression instruction is missing or too long")
    return instruction


def _lane(lane, rows, originals, task):
    # Output source order is fixed by the original evidence input.
    choices = {mid: rows[mid][lane] for mid in originals if lane in rows.get(mid, {})}
    if lane == "grounding":
        if any(flag is not True for flag in choices.values()):
            raise ValueError("Grounding use must be true")
        return list(choices), []
    if lane == "expression":
        return {mid: _expression(note, originals[mid], task) for mid, note in choices.items()}, []
    if any(role not in ("REQUIRED", "OPTIONAL") for role in choices.values()):
        raise ValueError("Unknown influence use")
    opened = "REQUIRED" in choices.values()
    positions = {mid: "C" if role == "REQUIRED" else "B" for mid, role in choices.items()} if opened else {}
    return {"hard_gate_open": opened, "positions": positions}, [] if opened else list(choices)


def direct_proposal(task, history, shared_plan, active, receipt):
    """Return pre-arbitration packet, lane validation statuses and withheld optional IDs."""
    active = tuple(initial_state(tuple(active))) if history else ()
    task_view = public(task, history)
    task_view.payload()  # Validate original IDs and spans even when used independently of direct_request.
    originals = {source.memory_id: source for source in task_view.memories}
    packet = {"task": task, "task_expert": shared_plan, "history": [], "uses": {}}
    if not active:
        if receipt is not None:
            raise ValueError("Unexpected proposal for an inactive route")
        return packet, {}, []
    if receipt is None:
        raise ValueError("Missing allocated proposal receipt")
    if receipt["status"] != "OK":
        return packet, dict.fromkeys(active, receipt["status"]), []
    invalid = "INVALID_DIRECT_CONTRACT"
    try:
        rows = _selected(receipt["answer"], originals, active)
    except (AttributeError, KeyError, TypeError, ValueError):
        return packet, dict.fromkeys(active, invalid), []

    statuses, visible, optional_only_ids = {}, set(), []
    for lane in active:
        try:
            use, withheld = _lane(lane, rows, originals, task_view)
        except (AttributeError, KeyError, TypeError, ValueError):
            statuses[lane] = invalid
            continue
        packet["uses"][lane] = use
        statuses[lane] = "OK"
        visible.update(use["positions"] if lane == "influence" else use)
        if lane == "influence":
            optional_only_ids = withheld
    packet["history"] = [source for source in history if source["memory_id"] in visible]
    return packet, statuses, optional_only_ids


def closes_content(packet, optional_only_ids):
    """Equivalent to a nonempty candidates(...) list on the incumbent deployable route."""
    uses = packet["uses"]
    return (uses.get("influence", {}).get("hard_gate_open") is False
            and bool(optional_only_ids or uses.get("grounding") or uses.get("expression")))


def self_check():
    """Synthetic cases, no saved development material or service access."""
    from itertools import combinations, product
    from generalist import generalist_packet
    from compiler import candidates
    from specialist_contracts import LANES

    task = {"query": "Write a response for our event.", "current_context": "", "facts": []}
    sources = [{"memory_id": "s-1", "text": "I prefer bold emphasis on key points."},
               {"memory_id": "s-2", "text": "The usual venue is indoors."}]
    note = {"keep_span_ids": ["s-1:S0"], "task_anchor": "Write a response",
            "use_instruction": "Use bold emphasis on existing key points."}
    task_plan = {"fixture": "shared plan never enters proposal input"}
    def receipt(rows):
        return {"status": "OK", "answer": json.dumps({"selected": rows})}

    cases = 0
    for count in range(4):
        for active in combinations(LANES, count):
            if active:
                base = generalist_request(task, sources, initial_state(active), 1, count)
                direct = direct_request(task, sources, active)
                assert direct["messages"][0] != base["messages"][0]
                assert {**direct, "messages": [base["messages"][0], *direct["messages"][1:]]} == base
            for first, second, grounded, style in product(
                ("NONE", "OPTIONAL", "REQUIRED") if "influence" in active else ("NONE",),
                ("NONE", "OPTIONAL", "REQUIRED") if "influence" in active else ("NONE",),
                (False, True) if "grounding" in active else (False,),
                (False, True) if "expression" in active else (False,),
            ):
                sparse = [{"memory_id": s["memory_id"]} for s in sources]
                for i, choice in enumerate((first, second)):
                    if choice != "NONE":
                        sparse[i]["influence"] = choice
                if grounded:
                    sparse[1]["grounding"] = True
                if style:
                    sparse[0]["expression"] = note
                selected = [row for row in reversed(sparse) if len(row) > 1]
                packet, statuses, optional = direct_proposal(
                    task, sources, task_plan, active, receipt(selected) if active else None)
                # The fixture supplies separate legal incumbent proposals as a compiler reference.
                # No production direct path constructs a ranking or invents a missing use.
                orders = {"NONE": "ABC", "OPTIONAL": "BAC", "REQUIRED": "CAB"}
                rank_fixture = {s["memory_id"]: orders[c] for s, c in zip(sources, (first, second))}
                expr_fixture = [{"memory_id": s["memory_id"], "effect": "COMPATIBLE_ONLY",
                                 "keep_span_ids": [], "task_anchor": None, "use_instruction": None}
                                for s in sources]
                if style:
                    expr_fixture[0].update(note, effect="SUPPORT")
                all_lanes = {"influence": {"rankings": [{"memory_id": mid, "order": order}
                                                        for mid, order in rank_fixture.items()]},
                             "grounding": {"context_ids": ["M2"] if grounded else []},
                             "expression": {"memory_effects": expr_fixture}}
                ref, ref_status = generalist_packet(task, sources, task_plan, {k: all_lanes[k] for k in active})
                assert packet == ref and statuses == ref_status
                assert closes_content(packet, optional) == bool(candidates(task, sources, ref, rank_fixture))
                cases += 1
    for bad in ([{"memory_id": "missing", "grounding": True}],
                [{"memory_id": "s-1", "grounding": True}] * 2,
                [{"memory_id": "s-1", "expression": note}]):
        packet, statuses, _ = direct_proposal(task, sources, task_plan, ["grounding"], receipt(bad))
        assert not packet["uses"] and statuses["grounding"] == "INVALID_DIRECT_CONTRACT"
    bad_note = {**note, "task_anchor": "absent text"}
    packet, statuses, _ = direct_proposal(task, sources, task_plan, ["grounding", "expression"],
                                          receipt([{"memory_id": "s-1", "grounding": True, "expression": bad_note}]))
    assert packet["uses"] == {"grounding": ["s-1"]} and statuses["expression"] == "INVALID_DIRECT_CONTRACT"
    packet, statuses, _ = direct_proposal(task, sources, task_plan, LANES, {"status": "ERROR", "answer": None})
    assert not packet["history"] and not packet["uses"] and set(statuses.values()) == {"ERROR"}
    return {"matched_synthetic_packets_and_closures": cases, "invalid_or_transport_fixtures": 5}


if __name__ == "__main__":
    print(json.dumps(self_check()))
