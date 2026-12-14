"""Preserve the recipient's decision when applying an author's brevity preference."""
import json
from qamc.message_focus import COMMON, TRIM

KEEP = """Read the assignment before using the draft. Privately imagine the same
request from an author with no preference about length. Identify what the recipient
would have to know to act on this particular message. Protect the substance of the
message itself: the requested outcome, its concrete basis, and any steps or timing
needed to carry it out. Take the supporting facts only from the supplied material.
Check each deletion: would the recipient need a follow-up to recover that fact?
If so, retain it in simpler words. Remove background, praise and redundant closings
before removing information that affects a decision. Never output this checklist."""

PLAIN = """Use everyday words, short sentences and a compact note of about 45 to 55 words."""
COURTEOUS = """Use a concise professional note of about 65 to 80 words."""
SHARED = """Count the greeting and signature in the length guidance. Keep the message readable.
Prefer one specific reason to a list of vague claims. Preserve essential information even
when the length guidance cannot be met."""


def request(previous, arm):
    """Same original assignment, draft, author sources and soft length budget for both arms."""
    strategy = {"trim":TRIM, "keep":KEEP}[arm]
    system, payload = previous["messages"]
    data = json.loads(payload["content"])
    if not data["draft"].strip() or not data["assignment"].strip():
        raise ValueError("Missing correspondence input")
    sources = [e["source"] for e in data["author_style"]]
    if any(not s for s in sources) or len(sources)!=len(set(sources)):
        raise ValueError("Invalid author records")
    preferences = [e["preference"].lower() for e in data["author_style"]]
    if any("short" in p and "simple" in p for p in preferences):
        length = PLAIN
    elif any("concise" in p for p in preferences):
        length = COURTEOUS
    else:
        raise ValueError("No brevity instruction")
    system = dict(system,content="\n".join((COMMON,strategy,length,SHARED)))
    return dict(previous,messages=[system,payload])
