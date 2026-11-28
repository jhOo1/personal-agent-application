"""Apply one exact block edit with a program-generated conditional frame."""
import re

MODES = {"REPLACE", "VERIFY"}
ANCHORS = {"source_id", "quote"}
OPERANDS = {"condition", "verification", "on_pass", "fallback"}


def plain(value, limit=480):
    return isinstance(value, str) and 1 <= len(value.strip()) <= limit and "\n" not in value


def render(plan, packet):
    draft = packet["draft"]
    if plan == {"mode": "KEEP"}:
        return draft, "KEEP"
    if not isinstance(plan, dict) or plan.get("mode") not in MODES:
        raise ValueError("Invalid revision command")
    mode = plan["mode"]
    required = {"mode", "block", "evidence", "fallback"}
    if mode == "VERIFY":
        required |= OPERANDS
    if set(plan) != required:
        raise ValueError("Unexpected revision operands")
    block = plan["block"]
    if (not isinstance(block, str) or not block.strip() or len(block) > 1200
            or draft.count(block) != 1):
        raise ValueError("Target must uniquely match an exact block")
    start = draft.index(block)
    end = start + len(block)
    if (start and draft[start - 1] != "\n") or (end < len(draft) and draft[end] != "\n"):
        raise ValueError("Target must contain whole lines")
    texts = {entry["memory_id"]: entry["text"] for entry in packet["source_evidence"]}
    texts["QUERY"] = packet["task"]["query"]
    witnesses = plan["evidence"]
    if not isinstance(witnesses, list) or not 1 <= len(witnesses) <= 2:
        raise ValueError("An edit requires one or two source anchors")
    for witness in witnesses:
        if (not isinstance(witness, dict) or set(witness) != ANCHORS
                or not plain(witness["source_id"], 64) or not plain(witness["quote"])
                or witness["quote"] not in texts.get(witness["source_id"], "")):
            raise ValueError("Source anchor does not match")
    if not plain(plan["fallback"]):
        raise ValueError("Missing runnable alternative")
    fallback = plan["fallback"].strip()
    if mode == "REPLACE":
        replacement = fallback
    else:
        if any(not plain(plan[key]) for key in OPERANDS):
            raise ValueError("Each conditional branch requires an operand")
        positive = plan["on_pass"].strip()
        if positive == fallback:
            raise ValueError("The fallback must differ")
        condition = plan["condition"].strip()
        check = plan["verification"].strip()
        if re.search(r"[\u3400-\u9fff]", packet["task"]["query"]):
            replacement = (
                f"先核实：{check}\n"
                f"- 若确认以下条件成立：{condition}\n  {positive}\n"
                f"- 若不成立或无法确认：{fallback}"
            )
        else:
            replacement = (
                f"First verify: {check}\n"
                f"- If confirmed: {condition}\n  {positive}\n"
                f"- If not confirmed or not met: {fallback}"
            )
    return draft[:start] + replacement + draft[end:], mode
