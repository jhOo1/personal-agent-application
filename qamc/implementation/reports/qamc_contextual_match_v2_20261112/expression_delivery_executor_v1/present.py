"""Execute limited body emphasis and a supported sender signature projection."""
from pathlib import Path
import re
from runpy import run_path


HERE = Path(__file__).resolve().parent
IDENTITY = run_path(str(HERE.parent / "recipient_identity_projection_v1/project.py"))
MARKUP = run_path(str(HERE.parent / "expression_terminal_render_v1/render.py"))


def signature_range(draft):
    lines = list(re.finditer(r"[^\r\n]+", draft))
    closings = [i for i, match in enumerate(lines) if IDENTITY["CLOSING"].fullmatch(match.group())]
    if len(closings) != 1 or closings[0] + 1 >= len(lines):
        return None
    return lines[closings[0] + 1]


def formal_signature(draft, packet, span):
    if span is None:
        return draft, False
    identity, _ = IDENTITY["person"](
        {"public_task": packet["task"], "original_sources": packet["history"]})
    if identity is None:
        return draft, False
    name, alias = identity
    a, n = re.escape(alias), re.escape(name)
    combined = rf"(?:{a}\s+\(\s*{n}\s*\)|{n}\s+\(\s*{a}\s*\)|{a}\s+{n}|{a})"
    match = re.fullmatch(rf"([ \t]*){combined}([ \t]*)", span.group(), re.I)
    if match is None:
        return draft, False
    replacement = match[1] + name + match[2]
    return draft[:span.start()] + replacement + draft[span.end():], True


def body_anchor(draft, quote, signature):
    """Return an unambiguous lexical anchor in a real body line."""
    if (signature is None or not isinstance(quote, str) or not 10 <= len(quote) <= 200 or quote != quote.strip()
            or any(token in quote for token in ("\n", "\r", "[", "]", "*", "`", "_", "<", ">"))
            or draft.count(quote) != 1):
        return None
    start = draft.index(quote)
    end = start + len(quote)
    line_start = draft.rfind("\n", 0, start) + 1
    line_end = draft.find("\n", end)
    line = draft[line_start:len(draft) if line_end < 0 else line_end].strip()
    if (MARKUP["META"].match(line) or line.startswith(("#", "-", ">", "*"))
            or start >= signature.start()
            or (start and draft[start - 1].isalnum())
            or (end < len(draft) and draft[end].isalnum())):
        return None
    return start, end


def apply_presentation(draft, packet, proposed):
    if (not isinstance(proposed, dict) or proposed.keys() != {"emphasis", "signature"}
            or proposed["signature"] not in ("KEEP", "USE_SUPPORTED_FORMAL_NAME")
            or (proposed["emphasis"] is not None and not isinstance(proposed["emphasis"], str))):
        return draft, {"status": "INVALID_OPERATION", "emphasis": False, "signature": False}
    signature = signature_range(draft)
    if proposed["signature"] == "USE_SUPPORTED_FORMAL_NAME":
        result, changed_signature = formal_signature(draft, packet, signature)
    else:
        result, changed_signature = draft, False
    emphasis = proposed["emphasis"]
    instructions = "\n".join(packet["task"].get(k) or "" for k in ("query", "current_context"))
    enabled = (MARKUP["approved_emphasis"](packet) and not MARKUP["PLAIN"].search(instructions)
               and not any(marker in draft.lower() for marker in ("**", "__", "<strong", "```")))
    anchor = body_anchor(draft, emphasis, signature) if enabled else None
    if anchor is not None:
        start, end = anchor
        result = result[:start] + "**" + result[start:end] + "**" + result[end:]
    status = "ANCHOR_REJECTED" if emphasis is not None and anchor is None else "VALID"
    return result, {"status": status, "emphasis": anchor is not None, "signature": changed_signature}
