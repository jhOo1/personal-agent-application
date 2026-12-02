"""Optional terminal adapter for a generated plan that asks for unfinished correspondence."""
import json
import re


LETTER = re.compile(r"\b(?:letter|e-?mail|correspondence)\b|信函|邮件|书信", re.I)
TEMPLATE = re.compile(r"\b(?:templates?|placeholders?|fill[- ]in[- ]the[- ]blank)\b|模板|占位符", re.I)
DIRECTIVE = re.compile(
    r"\b(?:use|using|include|including|insert|leave|allow|provide|add)\b"
    r"[^.;!?\n]{0,65}?\b(?:placeholders?|blanks?|bracketed fields?)\b", re.I)
NEGATED = re.compile(r"\b(?:avoid|never|without|no|not|don't|do not|mustn't)\b", re.I)


def adapt_wire(wire):
    messages = wire["messages"]
    try:
        packet = json.loads(messages[-1]["content"])
    except (ValueError, TypeError):
        return wire
    if not isinstance(packet, dict) or not isinstance(packet.get("task_expert"), dict):
        return wire
    plan = packet["task_expert"]
    if not LETTER.search(plan["deliverable"]) or TEMPLATE.search(packet["task"]["query"]):
        return wire
    for instruction in [plan["deliverable"], *plan["requirements"], *plan["open_decisions"], *plan["delivery_checks"]]:
        for clause in re.split(r"[.;!?\n]", instruction):
            if DIRECTIVE.search(clause) and not NEGATED.search(clause):
                content = json.dumps({**packet, "task_expert": None}, ensure_ascii=False)
                return {**wire, "messages": [*messages[:-1], {**messages[-1], "content": content}]}
    return wire
