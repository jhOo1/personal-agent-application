"""Generate a complete deliverable where only one binding remains unresolved."""

from copy import deepcopy
import json

from qamc.common import parse_object


ROUTER = """Choose the delivery mode using Current Task, fixed facts and the history already exposed to the native writer.
This is not a history selection or sentiment decision. Do not produce the final response.
PROVISIONAL: the current user requested a concrete deliverable or decision aid; a material parameter is missing
for its final instance, but a specific and useful part of the requested deliverable can be completed using the
available task facts and applicable preferences, without assuming or fabricating the missing value.
STANDARD: the task can be answered normally, the unknown is incidental, or the user wants general information
or open-ended reflection rather than the requested bounded deliverable.
BLOCKED: the missing information prevents useful and responsible delivery of any substantive requested part,
or a guess would materially change an irreversible, consequential or factual commitment. Current facts and
the requested scope dominate older memory. If the intended subject/recipient or applicability is unresolved,
do not infer it. A generic clarification question is not a proposed deliverable.
Return one JSON object with only mode for STANDARD or BLOCKED. For PROVISIONAL return JSON with exactly
mode, now and deferred. now names a concrete portion to deliver now, without writing the answer. deferred
names only the unknown parameter and what it affects. Use the language of the current request."""

GENERAL = """Use the supplied planning note only as guidance. Complete the current task as helpfully and concretely
as possible. Apply the current facts and relevant original evidence, respect the requested format, and avoid
unsupported assumptions. Ask a focused question when clarification is helpful."""

DEFERRED = """Finish the requested portion that is supported now. Give the reader a usable provisional result
that applies all relevant constraints without depending on the unresolved parameter. Leave only the unresolved
binding conditional or open. Then ask the smallest question that resolves it, if it is still needed. Do not
invent the missing value, claim verification, expose irrelevant memory, or turn a tentative plan into a factual
or irreversible commitment. Keep the original requested format and necessary content. If writing a message on
the user's behalf, address any remaining question to the intended recipient within that message."""


def route(raw):
    value = parse_object(raw)
    mode = value.get("mode")
    if mode in ("STANDARD", "BLOCKED") and set(value) == {"mode"}:
        return value
    if mode != "PROVISIONAL" or set(value) != {"mode", "now", "deferred"}:
        raise ValueError("unknown delivery decision")
    for key in ("now", "deferred"):
        text = value[key]
        if not isinstance(text, str) or not 6 <= len(text.strip()) <= 240:
            raise ValueError("invalid delivery note")
    return value


def actor_wire(original, decision, arm):
    if decision["mode"] != "PROVISIONAL":
        raise ValueError("no delivery intervention on this mode")
    wire = deepcopy(original)
    system, _ = wire["messages"]
    rule = {"GENERAL": GENERAL, "DPD": DEFERRED}[arm]
    if system["role"] != "system":
        raise ValueError("unsupported native input")
    system["content"] += "\n\nDelivery planning note (not additional facts):\n"
    system["content"] += json.dumps({"now": decision["now"], "deferred": decision["deferred"]}, ensure_ascii=False)
    system["content"] += "\n\n" + rule
    return wire
