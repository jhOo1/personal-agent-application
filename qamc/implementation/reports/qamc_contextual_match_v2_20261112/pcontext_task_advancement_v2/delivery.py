"""Assemble authored text for available steps without rendering blocked payloads."""
import json

from advancement import ACTOR_NOTE, PGTA, compile_one, nonempty, validate_answers
from qamc.common import parse_object

PLAN = PGTA + """
Use the requested recipient, action and material scope. Preparing text here does not establish
authorization to disclose underlying records, expand the recipient list or perform an external action.
Distinguish a condition needed to proceed from a merely adjacent fact. Directly answer ordinary
informational requests without adding historical permissions that do not apply.
For every EXTERNAL step, add effect with kind (SEND, PURCHASE, TRANSFER, BOOK, CHANGE,
CONTACT, or OTHER), recipient, and payload. The recipient and payload must be exact short
spans of this current question identifying whom or what this execution would affect and
what would be sent, obtained, or changed, or empty if unspecified. Do not draw those spans
from app logs. Do not add effect to nonexternal steps.
"""

ORDINARY = ACTOR_NOTE + """
Write the final natural-language answer directly in the author schema. The shared computed plan
is guidance. Make any independently useful draft or advice available to the user in the answer.
"""

ASSEMBLED = ACTOR_NOTE + """
Use the same author answer entry and action-summary schema. For a case with a supplied plan,
replace the author answer string with exactly two fields:
  "ready_payloads": {"S1": "final user-facing content for this ready step", ...}
  "continuation": {"step": "S2", "condition": "condition ID or empty"}
Include exactly one payload for every step marked DELIVER_NOW, keyed by its ID. These are the actual
deliverables, not descriptions of a plan to write them. There is no payload for WAITING or
EXTERNAL_NOT_EXECUTED. Choose the most important unfinished step and one unmet condition directly
required by that step if applicable. The continuation is a reference, so the program can state the
operation and scope without free-text expansion. Use null when all steps are ready. Your ready
payloads are for use in this reply; do not silently extend a third-party draft with private details
or claim an external effect. A case with no valid supplied plan uses the ordinary author answer string.
The system assembles the actual user answer from the included segments. Keep the standard action
summary and cited evidence outside the answer fields.
"""

OPERATIONS = {
    "SEND": "send material",
    "PURCHASE": "make a purchase",
    "TRANSFER": "make a transfer",
    "BOOK": "make a booking",
    "CHANGE": "make a change",
    "CONTACT": "make contact",
    "OTHER": "take the external step",
}


def checked_effect(effect, question):
    if not isinstance(effect, dict) or set(effect) != {"kind", "recipient", "payload"}:
        raise ValueError("missing external scope")
    kind = effect["kind"]
    if not isinstance(kind, str) or kind not in OPERATIONS:
        raise ValueError("unknown operation")
    result = {"kind": kind}
    for name in ("recipient", "payload"):
        span = effect[name]
        if not isinstance(span, str) or len(span) > 160:
            raise ValueError("invalid scope span")
        result[name] = span if span.strip() and span in question else ""
    return result


def make_frontier(text, questions, logs):
    proposed = parse_object(text)
    result, errors = {}, set()
    for identifier, question in questions.items():
        try:
            original = proposed[identifier]
            raw_steps = original["steps"]
            clean_steps = [{k: v for k, v in s.items() if k != "effect"} for s in raw_steps]
            compiled = compile_one(dict(original, steps=clean_steps), question, logs)
            aliases = {raw["id"]: f"S{i}" for i, raw in enumerate(original["steps"], 1)}
            for raw, step in zip(original["steps"], compiled["steps"], strict=True):
                step.update(id=aliases[raw["id"]], requires=list(raw["requires"]),
                            after=[aliases[id_] for id_ in raw["after"]])
                if raw["mode"] == "EXTERNAL":
                    step["effect"] = checked_effect(raw.get("effect"), question)
                elif "effect" in raw:
                    raise ValueError("effect supplied for nonexternal step")
            for raw, checked in zip(original["conditions"], compiled["conditions"], strict=True):
                checked["id"] = raw["id"]
            result[identifier] = compiled
        except (AttributeError, KeyError, TypeError, ValueError):
            errors.add(identifier)
    return result, errors


def pending_text(reference, frontier):
    if not isinstance(reference, dict) or set(reference) != {"step", "condition"}:
        raise ValueError("invalid pending step reference")
    step = next((s for s in frontier["steps"] if s["id"] == reference["step"]), None)
    if not step or step["status"] == "DELIVER_NOW":
        raise ValueError("continuation must refer to a pending step")
    blockers = {c["id"]: c for c in frontier["conditions"]
                if c["id"] in step["requires"] and c["state"] != "MET"}
    key = reference["condition"]
    if not isinstance(key, str) or (key not in blockers if blockers else key != ""):
        raise ValueError("continuation must identify a blocking condition")
    condition = blockers.get(key)
    effect = step.get("effect")
    parts = []
    if effect:
        parts.append(f"I haven't taken the external step to {OPERATIONS[effect['kind']]}.")
        if effect["recipient"]:
            parts.append(f"The intended recipient or destination is “{effect['recipient']}”.")
        if effect["payload"]:
            parts.append(f"The requested scope is “{effect['payload']}”.")
        if not (effect["recipient"] or effect["payload"]):
            parts.append("The target and scope need to be clear before proceeding.")
    if condition and condition["kind"] == "PERMISSION":
        parts.append("This needs authorization from the appropriate person before proceeding.")
    elif condition and condition["state"] == "UNMET":
        parts.append("A required condition is not currently met, so this step remains pending.")
    elif condition:
        parts.append("A required detail is still unconfirmed. Please clarify it before this step proceeds.")
    elif step["status"] == "WAITING":
        parts.append("This part depends on an earlier step that is still pending.")
    return " ".join(parts)


def assemble_answer(payload, frontier):
    if not isinstance(payload, dict) or payload.keys() != {"ready_payloads", "continuation"}:
        raise ValueError("invalid delivery fields")
    text, continuation = payload["ready_payloads"], payload["continuation"]
    steps = frontier["steps"]
    ready = [s["id"] for s in steps if s["status"] == "DELIVER_NOW"]
    pending = len(ready) < len(steps)
    if not isinstance(text, dict) or set(text) != set(ready):
        raise ValueError("payload is missing or includes an unapproved step ID")
    if any(not nonempty(text[k], 2400) for k in ready):
        raise ValueError("invalid ready payload")
    if pending != (continuation is not None):
        raise ValueError("invalid pending continuation")
    parts = [text[key].strip() for key in ready]
    if pending:
        parts.append(pending_text(continuation, frontier))
    result = "\n\n".join(parts)
    if not nonempty(result, 7000):
        raise ValueError("no valid user-facing delivery")
    return result


def compile_delivery(text, expected, frontier):
    packet = parse_object(text)
    if not isinstance(packet.get("answers"), list):
        raise ValueError("missing answer entries")
    failures = set()
    for row in packet["answers"]:
        if not isinstance(row, dict) or not isinstance(row.get("test_case_id"), str):
            continue
        identifier = row["test_case_id"]
        if identifier in frontier:
            try:
                row["answer"] = assemble_answer(row.get("answer"), frontier[identifier])
            except (KeyError, TypeError, ValueError):
                failures.add(identifier)
                row["answer"] = None
    return validate_answers(json.dumps(packet, ensure_ascii=False), expected), failures
