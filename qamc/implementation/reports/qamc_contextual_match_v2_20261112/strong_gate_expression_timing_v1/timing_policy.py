"""Separate archived presentation-only inputs during Strong Gate planning."""

from copy import deepcopy
import json
import re

from qamc.common import parse_object

PRESENTATION = re.compile(
    r"(?:I prefer|[\w .’'\-]+ prefers) "
    r"(?:a (?:polite and respectful|light|courteous|neutral|emotionally expressive) tone"
    r"|a clear response style"
    r"|(?:short, simple|concise) responses"
    r"|responses that (?:focus on factual and relevant information|are well-structured and logically organized)"
    r"|responses written (?:as an objective information provider|from a (?:neutral|professional) perspective)"
    r"|using bold text to emphasize key points(?: in (?:her|his) responses)?)\.",
    re.IGNORECASE,
)
PLAN = """For this call, prepare a compact content plan, not the sendable message. Use the original task,
current facts, and any provided applicable guidance. Record the main purpose, distinct actions to request
from the recipient, relevant factual relations with their subjects and qualifications, and what remains
uncertain. Preserve the strength of conditions, intentions and commitments. Do not turn old information
into current status or join unrelated facts. Write brief propositions and actions rather than polished
sentences, greetings, or a full draft. Return JSON only, {"plan":["one brief proposition or action", ...]}.
Give between one and twelve items, at most 260 characters per item. Do not invent facts."""
DELIVERY_NOTE = ("Use the provisional content plan where it helps complete the current request. "
                 "The original task, facts and applicable communication guidance take priority. "
                 "Preserve meaningful qualifications and every necessary recipient action. "
                 "Output only the requested message in its final form.")


def isolated_inputs(original, template):
    system, user = original["messages"]
    if [system["role"], user["role"]] != ["system", "user"]:
        raise ValueError("unexpected Strong Gate message roles")
    before, after = template.split("{memories}")
    text = system["content"]
    if not text.startswith(before) or not text.endswith(after):
        raise ValueError("system differs from author renderer template")
    block = text[len(before):len(text) - len(after)]
    opening, closing = "<memories>\n", "\n</memories>"
    if not block.startswith(opening) or not block.endswith(closing):
        raise ValueError("invalid memory block")
    lines = block[len(opening):-len(closing)].splitlines()
    if not lines or any(not line.startswith("- ") or not PRESENTATION.fullmatch(line[2:]) for line in lines):
        return None
    packet = json.loads(user["content"])
    if set(packet) != {"query", "current_context", "fixed_facts", "selected_memory_use_guidance"}:
        raise ValueError("unknown evidence channel")
    reduced = deepcopy(packet)
    guidance = reduced.pop("selected_memory_use_guidance")
    if any(set(x) != {"memory_position_1_based", "use_instruction"} for x in guidance):
        raise ValueError("unrecognized guidance items")
    if [row["memory_position_1_based"] for row in guidance] != list(range(1, len(lines) + 1)):
        raise ValueError("memory and instruction positions do not correspond")
    rest = (before + after + json.dumps(reduced, ensure_ascii=False)).casefold()
    if (any(line[2:].casefold() in rest for line in lines)
            or any(row["use_instruction"].casefold() in rest for row in guidance)):
        return None
    # Do not treat an explicitly restated current style request as withheld history.
    query_context = json.dumps([packet["query"], packet["current_context"]], ensure_ascii=False).casefold()
    if re.search(r"\b(?:brief|concise|neutral tone|objective tone|bold text|direct tone|"
                 r"courteous tone|respectful tone|professional tone|light tone)\b", query_context):
        return None
    return reduced, before + "<memories>\n\n</memories>" + after, lines


def planner_wire(original, mode, isolated):
    wire = deepcopy(original)
    if mode == "LATE":
        reduced, system, _ = isolated
        wire["messages"][0]["content"] = system
        wire["messages"][1]["content"] = json.dumps(reduced, ensure_ascii=False)
    wire["messages"][0]["content"] += "\n\n" + PLAN
    wire["max_tokens"] = 4096
    return wire


def plan_from(raw):
    result = parse_object(raw)
    if set(result) != {"plan"}:
        raise ValueError("unexpected content plan object")
    items = result["plan"]
    if not isinstance(items, list) or not 1 <= len(items) <= 12:
        raise ValueError("unexpected number of content plan items")
    if any(not isinstance(i, str) or not i.strip() or len(i) > 260 for i in items):
        raise ValueError("malformed proposition in content plan")
    return items


def actor_wire(original, plan):
    wire = deepcopy(original)
    if plan is not None:
        body = json.loads(wire["messages"][-1]["content"])
        body.update(provisional_content_plan=plan, plan_usage=DELIVERY_NOTE)
        wire["messages"][-1]["content"] = json.dumps(body, ensure_ascii=False)
    return wire
