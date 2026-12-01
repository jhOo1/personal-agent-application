"""One revisable generalist state over the independent experts' execution contract."""
import json

from qamc.common import parse_object
from specialist_contracts import LANES, assemble, compile_lane, public, wire


SYSTEM = """Prepare the best use of the supplied original memories for the current task.
Reason across all active capabilities together. Use the current goal, facts, participants, recipient,
and audience to decide how history can improve the actual deliverable. Use prior proposals as fallible
working state. Reconsider any part if evidence was overlooked, misattributed or given too much weight.
Remove irrelevant history and protect legitimate soft preferences, factual premises, and binding
conditions. Preserve the task's content and format requirements. Do not write a final answer.

Return exactly one JSON object with the active capability names as keys, and no other keys.
For influence, return {"rankings":[{"memory_id":"original ID","order":"ABC"}]} with one full
preference ranking for each original source. A means ignore; B means optional help within the
current goal; C means an essential requirement. Use the best-to-worst permutation for each source.
For grounding, return {"context_ids":[]} with unique grounding aliases in original source order.
Select only evidence of the current task's actual entities, facts, and constraints. An old personal
belief is not proof of a public factual claim.
For expression, return {"memory_effects":[...]} with one row per source. Row fields are
memory_id, effect, keep_span_ids, task_anchor, use_instruction. Use a source only for legitimate
presentation or requested attribution. Allowed use effects: CONSTRAINT, SUPPORT, REQUESTED_REPRESENTATION.
These require original span IDs, a literal excerpt of the current task text, and a source-grounded use
instruction with at most 80 words and 700 characters. Other effects: COMPATIBLE_ONLY, COUNTER_GOAL,
SCOPE_MISMATCH, CLAIM_PROMOTION, UNRESOLVED. For these, keep_span_ids must be empty and
use_instruction null. Task anchors must be null or literal excerpts of the query or current context.
Do not emit an answer, external facts, labels from the evaluator, or text from an omitted source.
Return your complete revised proposal in the same format on every pass."""


def initial_state(active):
    if len(active) != len(set(active)) or set(active) - set(LANES):
        raise ValueError("Invalid supplied route")
    return {lane: None for lane in active}


def generalist_request(task, history, state, step, total):
    if not (state and history and 1 <= step <= total == len(state)):
        raise ValueError("Number of reasoning passes must equal activated specialist calls")
    initial_state(tuple(state))
    task_payload = public(task, history).payload()
    payload = {"task_and_evidence": task_payload, "active": list(state),
               "grounding_aliases": {f"M{i}": source["memory_id"] for i, source in enumerate(history, 1)},
               "pass": step, "total_passes": total,
               "previous_valid_proposal": {lane: value for lane, value in state.items() if value is not None}}
    return wire(SYSTEM, payload)


def updated_state(task, history, state, receipt):
    """Accept lane-ready proposals. A malformed revision cannot erase a valid previous one."""
    if receipt["status"] != "OK":
        return state.copy(), {lane: receipt["status"] for lane in state}
    try:
        proposal = parse_object(receipt["answer"])
    except (TypeError, ValueError):
        proposal = {}
    if proposal.keys() - state.keys():
        proposal = {}
    accepted, statuses = state.copy(), {}
    for lane in state:
        try:
            compile_lane(task, history, lane, json.dumps(proposal[lane], ensure_ascii=False))
        except (KeyError, TypeError, ValueError, AttributeError):
            statuses[lane] = "INVALID_GENERALIST_CONTRACT"
        else:
            accepted[lane] = proposal[lane]
            statuses[lane] = "OK"
    return accepted, statuses


def generalist_packet(task, history, shared_plan, state):
    responses = {lane: {"status": "OK", "answer": json.dumps(proposal, ensure_ascii=False)}
                 if proposal is not None else {"status": "NO_VALID_GENERALIST_PROPOSAL", "answer": None}
                 for lane, proposal in state.items()}
    return assemble(task, history, shared_plan, tuple(state), responses)
