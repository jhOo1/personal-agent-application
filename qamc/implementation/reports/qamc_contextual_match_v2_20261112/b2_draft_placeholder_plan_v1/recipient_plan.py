"""Recognize a message requested for a recipient and a plan suggesting unfinished fields."""
import json
import re

from pathlib import Path
from runpy import run_path

_original = run_path(str(Path(__file__).with_name("policy.py")))
LETTER, TEMPLATE = _original["LETTER"], _original["TEMPLATE"]

MESSAGE = re.compile(r"\b(?:messages?|notes?|repl(?:y|ies)|responses?)\b|回信|留言", re.I)
ADDRESSEE = re.compile(r"\b(?:recipient|addressee|addressed to|message to|reply to|write to|send to)\b|收件人|致函", re.I)
PLACE = re.compile(r"\b(?:placeholders?|fill[- ]in(?: fields?)?|bracketed (?:fields?|blanks?)|blank fields?)\b|占位符", re.I)
NEGATIVE = re.compile(r"\b(?:avoid(?:s|ing)?|never|without|no|not|omit(?:s|ting)?|remove[ds]?)\b|避免|不得", re.I)


def adapt_wire(wire):
    messages = wire["messages"]
    try:
        packet = json.loads(messages[-1]["content"])
    except (ValueError, TypeError):
        return wire
    if not isinstance(packet, dict) or not isinstance(packet.get("task_expert"), dict):
        return wire
    plan = packet["task_expert"]
    query = packet["task"]["query"]
    artifact = plan["deliverable"]
    correspondence = LETTER.search(artifact) or (MESSAGE.search(artifact) and ADDRESSEE.search(query + " " + artifact))
    if not correspondence or TEMPLATE.search(query):
        return wire
    for instruction in [*plan["requirements"], *plan["delivery_checks"]]:
        for clause in re.split(r"[.;!?\n]", instruction):
            if PLACE.search(clause) and not NEGATIVE.search(clause):
                content = json.dumps({**packet, "task_expert": None}, ensure_ascii=False)
                return {**wire, "messages": [*messages[:-1], {**messages[-1], "content": content}]}
    return wire
