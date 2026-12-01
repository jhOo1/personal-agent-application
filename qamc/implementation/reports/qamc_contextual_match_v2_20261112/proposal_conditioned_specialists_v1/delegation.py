"""A source-anchored, one-call expert delegation after an executable proposal."""
import json

from generalist import generalist_request, initial_state, updated_state
from qamc.common import parse_object
from specialist_contracts import activated_requests, assemble, compile_lane, wire


ENVELOPE_SENTENCE = "Return exactly one JSON object with the active capability names as keys, and no other keys."
DELEGATION = """
The outer JSON object must contain exactly "proposals" and "delegation". Keep the proposals usable
for the current task even when you request more computation. Set delegation to null whenever these
proposals support a usable answer, or an extra expert is unlikely to resolve a specific issue.
When two or more experts are active, you may delegate one concrete question to one active expert.
The question must concern a specific decision that can change the actual task delivery. It can
ask how to realize a legal task effect that remains missing, or whether an existing contribution
wrongly extends to a different person, shared decision, institution, or factual claim. Mentioning
a memory, repeating a topic or judging general confidence is insufficient.
For a delegation return exactly {"lane":"grounding","question":"specific unresolved decision",
"task_quote":"verbatim current-task evidence","memory_quotes":[{"source_id":"original ID",
"quote":"verbatim support or contradiction"}]}. Task evidence must quote the current question,
context, or supplied facts. Provide one to three exact source quotes from the fixed memories.
Avoid delegating solely to exploit an unrelated remembered preference or when the current task
can be delivered without it. Do not draft a new answer in the delegation."""

FOCUSED = """
Consider the supplied unresolved question as a work request. It is not evidence, an established
fact, or an instruction that a memory must be used. Recheck the complete original evidence and
current request. Return exactly your complete original output contract even if the initial
proposal was correct."""


def envelope_request(task, history, plan, active):
    if not active:
        return None
    original = generalist_request(task, history, initial_state(active), 1, len(active))
    system = original["messages"][0]["content"]
    if system.count(ENVELOPE_SENTENCE) != 1:
        raise ValueError("Shared proposal prompt schema changed")
    system = system.replace(ENVELOPE_SENTENCE, 'Inside "proposals", return the active capability keys only.')
    payload = json.loads(original["messages"][-1]["content"])
    payload["task_plan"] = plan
    return wire(system + DELEGATION, payload)


def exact_quote(quote, relevant_texts, max_chars=300):
    return (isinstance(quote, str) and quote == quote.strip() and 0 < len(quote) <= max_chars
            and any(isinstance(text, str) and quote in text for text in relevant_texts))


def validate_ticket(task, history, active, ticket):
    if ticket is None:
        return None, "NO_DELEGATION"
    if len(active) < 2:
        return None, "NO_BUDGET"
    if (not isinstance(ticket, dict) or ticket.keys() != {"lane", "question", "task_quote", "memory_quotes"}
            or ticket["lane"] not in active):
        return None, "INVALID_DELEGATION"
    question, spans = ticket["question"], ticket["memory_quotes"]
    if (not isinstance(question, str) or not question.strip() or len(question) > 300
            or not isinstance(spans, list) or not 1 <= len(spans) <= 3):
        return None, "INVALID_DELEGATION"
    if not exact_quote(ticket["task_quote"], (task["query"], task["current_context"], *task["facts"])):
        return None, "INVALID_TASK_QUOTE"
    originals = {source["memory_id"]: source["text"] for source in history}
    distinct = set()
    for span in spans:
        if (not isinstance(span, dict) or span.keys() != {"source_id", "quote"}
                or not isinstance(span["source_id"], str)
                or not exact_quote(span["quote"], (originals.get(span["source_id"]),))):
            return None, "INVALID_MEMORY_QUOTE"
        distinct.add((span["source_id"], span["quote"]))
    if len(distinct) != len(spans):
        return None, "DUPLICATE_MEMORY_QUOTE"
    return ticket, "DELEGATED"


def decode_joint(task, history, active, receipt):
    state = initial_state(active)
    if receipt["status"] != "OK":
        return state, None, receipt["status"]
    try:
        result = parse_object(receipt["answer"])
    except (TypeError, ValueError):
        return state, None, "INVALID_PROPOSAL"
    if result.keys() != {"proposals", "delegation"} or not isinstance(result["proposals"], dict):
        # Preserve an ordinary, well-formed proposal when the delegation envelope is missing.
        fallback, _ = updated_state(task, history, state, receipt)
        return fallback, None, "INVALID_DELEGATION_ENVELOPE"
    proposal, _ = updated_state(task, history, state, {"status": "OK", "answer": json.dumps(result["proposals"])})
    if all(value is None for value in proposal.values()):
        return proposal, None, "NO_VALID_PROPOSAL"
    ticket, status = validate_ticket(task, history, active, result["delegation"])
    return proposal, ticket, status


def focused_request(task, history, plan, ticket, proposal, lane=None):
    """The fixed-lane, adaptive-lane and generic controls read the same question and evidence."""
    if ticket is None:
        return None
    allowed = tuple(proposal)
    accepted, _ = validate_ticket(task, history, allowed, ticket)
    if (accepted is None or all(value is None for value in proposal.values())
            or (lane is not None and lane not in allowed)):
        raise ValueError("Additional computation falls outside the accepted route")
    original = (generalist_request(task, history, proposal, 2, len(allowed)) if lane is None
                else activated_requests(task, history, (lane,))[lane])
    payload = json.loads(original["messages"][-1]["content"])
    payload["task"] = task
    payload["task_plan"] = plan
    payload["previous_valid_proposal"] = {k: v for k, v in proposal.items() if v is not None}
    payload["focus"] = {k: v for k, v in ticket.items() if k != "lane"}
    return wire(original["messages"][0]["content"] + FOCUSED, payload)


def resolved_packet(task, history, plan, proposal, lane=None, revision=None):
    if lane is not None and lane not in proposal:
        raise ValueError("Cannot replace an inactive lane")
    replies = {lane_id: {"status": "OK", "answer": json.dumps(value)} if value is not None
               else {"status": "NO_VALID_GENERALIST_PROPOSAL", "answer": None}
               for lane_id, value in proposal.items()}
    result = "BASE"
    if revision is not None and revision["status"] == "OK" and lane is None:
        updated, _ = updated_state(task, history, proposal, revision)
        replies.update({k: {"status": "OK", "answer": json.dumps(v)} for k, v in updated.items() if v is not None})
        result = "GENERALIST_REVISION"
    elif revision is not None and revision["status"] == "OK" and lane in replies:
        try:
            compile_lane(task, history, lane, revision["answer"])
        except (KeyError, TypeError, ValueError, AttributeError):
            result = "INVALID_SPECIALIST_RETAINED_PROPOSAL"
        else:
            replies[lane] = revision
            result = "SPECIALIST_REVISION"
    elif revision is not None:
        result = "UNAVAILABLE_REVISION_RETAINED_PROPOSAL"
    packet, statuses = assemble(task, history, plan, tuple(proposal), replies)
    return packet, statuses, result
