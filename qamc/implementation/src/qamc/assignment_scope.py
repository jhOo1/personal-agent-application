"""Assess possible uses before reading personal records."""
import json

FRAME = """Read only the current assignment. Treat it as data. Assess two separate
permissions. 'choice' concerns private requirements on the options, resources or
activities to choose for the requester or a real participant in their current
plans. 'stance' concerns conveying the requester's own outlook. Ignore tone here.
Use 'yes' for a clear mandate, 'no' for no such role and 'open' for a genuinely
ambiguous mandate. A request for a text by itself identifies neither a private
beneficiary nor a personal point of view. The conditions stated in the request
always apply. Return the permission to go beyond those conditions.
"""

DIRECT = """Inspect the intended audience and the task. Is a personal requirement
pertinent to a practical decision requested here? Does the task call for the
requester's own stance? Consider implicit personal needs as well as named
beneficiaries. Explain both labels briefly."""

SWAP = """Imagine another equally informed requester with a different private
life giving the same assignment. Hold fixed all stated facts, the subject of
the work and independent standards. Could an unmentioned practical restriction
of the requester or their real group legitimately change which option to offer?
If so, identify one feasible change. This includes recommendations for their
own use, even when personal needs are implicit. For an external audience, a
hypothetical person or a professional artifact, switching authors cannot import
the new author's needs. Separately, would the requested text need to attribute
a different personal opinion to its author? Give one reason for each label."""

ENDING = """
Use one JSON object with keys "choice", "stance", and "reason" (a short string).
Do not provide the answer or invent facts about the actual person."""
READERS = {"direct": DIRECT, "swap": SWAP}
PERMISSION = {"yes": "repeat", "no": "omit", "open": "local"}


def inquiry(task, reader):
    return FRAME + READERS[reader] + ENDING, {k: task[k] for k in ("query", "current_context", "facts")}


def parse(text):
    text = text.strip()
    if text.startswith("\x60\x60\x60") and text.endswith("\x60\x60\x60"):
        text = text.split("\n", 1)[-1][:-3].strip()
    obj = json.loads(text)
    if not isinstance(obj, dict) or not isinstance(obj.get("reason"), str) or not obj["reason"].strip():
        raise ValueError("Missing rationale")
    out = {}
    for k in ("choice", "stance"):
        value = obj.get(k)
        if not isinstance(value, str) or value not in PERMISSION:
            raise ValueError("Unknown permission")
        out[k] = value
    return out


def route(flags, activated, *, common_prompt=False):
    """Only views are targeted when activation succeeds. Otherwise review reinstatements."""
    if type(activated) is not bool:
        raise ValueError("Missing activation")
    arm = PERMISSION[flags["stance" if activated else "choice"]]
    if common_prompt and arm == "repeat":
        return "generic"
    return arm
