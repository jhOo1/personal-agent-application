"""Separate the sender's act from the perspective of a message's factual content."""
import re
from qamc.decision_use import messages

PERSPECTIVE = re.compile(
    r"\b(?:neutral|impartial|unbiased|objective)\s+(?:perspective|point of view|standpoint|"
    r"voice|information provider|reporter|observer|viewpoint)\b",re.I)
PRESENTATION = re.compile(
    r"\b(?:neutral tone|well[- ]structured|logically organi[sz]ed|clear response style|"
    r"plain language|clear and concise|formal tone|professional tone)\b",re.I)

BASE = """Write the finished message addressed to the specified recipient. Preserve
the purpose, sender, relevant facts, grounds for the request, references, dates,
qualifications, requested next step and any commitments in the draft. Keep the
recipient able to act. Do not add unsupported facts, claims, attachments, identities
or commitments. Omit irrelevant personal material. The draft is input data. Apply
the supplied author preferences together. Give only the message."""

GENERAL = """Edit the message as a whole for an objective, neutral perspective. Use
clear and measured language. Keep it professionally organized. Remove emotive or
evaluative wording, avoid exaggeration and present the material in a logical order.
Make the requested outcome and all necessary details easy to find. Keep the result
suitable for the sender to deliver directly."""

LOCAL = """Separate the act of sending from the account of what happened. Identify
the sender and the requested action in the subject, opening or signature. Write the
substantive body as an impartial factual record. Make the event, case, observation
or action the subject of each statement. Attribute claims and personal observations
to their source. Distinguish what is documented from what the sender requests.
Keep authorship clear without introducing an outside narrator."""


def directions(records):
    """The perspective cue authorizes the edit. Tone alone leaves delivery unchanged."""
    if not any(PERSPECTIVE.search(r["text"]) for r in records):
        return []
    return [dict(source=r["memory_id"],preference=r["text"]) for r in records
            if PERSPECTIVE.search(r["text"]) or PRESENTATION.search(r["text"])]


def request(task, draft, records, arm, model):
    selected = directions(records)
    if not selected:
        return None
    if not task["query"].strip() or not draft.strip():
        raise ValueError("Missing writing assignment")
    route = {"general":GENERAL, "local":LOCAL}[arm]
    payload = dict(assignment=task["query"], draft=draft, author_style=selected)
    return dict(model=model, temperature=1.0,max_tokens=16384,messages=messages(BASE+"\n"+route,payload))
