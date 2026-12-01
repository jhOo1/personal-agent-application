"""Render source-approved emphasis without rewriting a completed answer."""
import re


EMPHASIS = re.compile(r"\b(?:prefer(?:s)?|like(?:s)?)\b[^.!?\n]{0,80}\b(?:bold|boldface)\b"
                      r"[^.!?\n]{0,44}\b(?:emphasiz\w*|highlight\w*|key points?)\b", re.I)
NEGATED = re.compile(r"\b(?:not|never|avoid|without|no|plain text)\b", re.I)
PLAIN = re.compile(r"\b(?:plain text|no (?:bold|formatting)|without (?:bold|formatting))\b", re.I)
META = re.compile(r"^(?:subject|to|from|date|dear\b|hello\b|hi\b|best\b|sincerely\b|"
                  r"kind regards\b|regards\b|yours\b|thank you\b)", re.I)
PARAGRAPH = re.compile(r"(?:\A|(?<=\n\n))[^\n]+")
FIRST_SENTENCE = re.compile(r"[^.!?]+[.!?](?=\s|$)")


def approved_emphasis(packet):
    expression = packet["uses"].get("expression", {})
    return any(
        (decision := expression.get(source["memory_id"]))
        and EMPHASIS.search(source["text"])
        and not NEGATED.search(source["text"])
        and re.search(r"\bbold(?:face)?\b", decision, re.I)
        and not PLAIN.search(decision)
        for source in packet["history"]
    )


def render_expression(answer, packet):
    """Return the answer and the two insertion positions, or preserve the original."""
    task = packet["task"]
    instructions = "\n".join(task.get(field) or "" for field in ("query", "current_context"))
    if (not approved_emphasis(packet) or PLAIN.search(instructions)
            or "**" in answer or "__" in answer or "<strong" in answer.lower() or "```" in answer):
        return answer, None
    for paragraph in PARAGRAPH.finditer(answer):
        line = paragraph.group().strip()
        if not line or META.match(line) or line.startswith(("#", "-", "*", ">", "[")):
            continue
        match = FIRST_SENTENCE.match(line)
        if not match or len(match.group()) < 28 or "[" in match.group() or "]" in match.group():
            continue
        start = paragraph.start() + len(paragraph.group()) - len(paragraph.group().lstrip())
        end = start + match.end()
        rendered = answer[:start] + "**" + answer[start:end] + "**" + answer[end:]
        return rendered, (start, end)
    return answer, None
