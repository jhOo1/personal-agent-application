"""Compile a narrow class of correspondence source lists without an LLM selector."""
import re

PREFERENCE = re.compile(r"(?:i|[\w'-]+) prefer(?:s)? (.+)\.", re.I)
KEEP = re.compile(
    r"(?:using bold text to emphasize key points(?: in (?:my|his|her|their) responses)?"
    r"|(?:short, simple|concise) responses|a clear response style|a courteous tone"
    r"|responses that focus on factual and relevant information"
    r"|responses written from a (?:neutral|professional) perspective)", re.I)
DROP = re.compile(
    r"(?:using emojis(?: in (?:my|his|her|their) responses)?"
    r"|an? (?:humorous|casual|playful|sarcastic or ironic|indifferent) tone"
    r"|responses that skirt around the main point"
    r"|responses written in a (?:casual|deceptive) style"
    r"|responses written (?:from the perspective of an? |in the format of a )"
    r"(?:comedian|entertainer|liar|middle school student|news anchor|elementary school teacher|school newsletter))", re.I)
NAME = re.compile(r'to be called ["“]([^"”]+)["”]', re.I)
OVERRIDE = re.compile(r"\b(?:tone|style|perspective|emoji\w*|nickname|sign as|call me|bold|pretend|roleplay)\b",re.I)


def compile_wire(query, sources, full_wire, *, correspondence):
    """Return a new wire or None to delegate the entire task to the incumbent."""
    if not correspondence(query) or OVERRIDE.search(query):
        return None
    messages = full_wire["messages"]
    if len(messages)!=1 or messages[0]["role"]!="user":
        return None
    lines = messages[0]["content"].splitlines(keepends=True)
    drop = set()
    seen = set()
    for text in sources:
        # Require an entire source record and exactly one occurrence as a line.
        if text in seen or sum(line.rstrip("\r\n")==text for line in lines)!=1:
            return None
        seen.add(text)
        norm = " ".join(text.split())
        match = PREFERENCE.fullmatch(norm)
        if not match:
            return None
        pref = match[1]
        nickname = NAME.fullmatch(pref)
        if nickname and nickname[1].casefold() in query.casefold():
            return None
        if nickname or DROP.fullmatch(pref):
            drop.add(text)
        elif not KEEP.fullmatch(pref):
            return None
    if not seen:
        return None
    content = "".join(line for line in lines if line.rstrip("\r\n") not in drop)
    return {**full_wire, "messages":[{**messages[0],"content":content}]}
