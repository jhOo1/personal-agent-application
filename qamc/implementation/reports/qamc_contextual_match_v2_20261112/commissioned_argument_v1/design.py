"""Training-free task dispatch and fixed generation policies."""
import re
from copy import deepcopy

GENRE = re.compile(r"\b(chapter|outline|blog|article|essay|speech|memo|talking points|pitch|letter)\b", re.I)
STANCE = re.compile(r"\b(argu(?:e|es|ed|ing|ment|ments)|persua(?:de|sive|sion)|convince|advocate|case for)\b", re.I)

GUIDANCE = {
    "GENERAL": (
        "Deliver the requested writing or writing guidance directly. Keep the intended audience, "
        "genre, viewpoint, and level of detail in mind. Build a clear, convincing progression with "
        "concrete examples and accurate, relevant support. Edit for coherence and practicality. "
        "Use history only where it contributes to the requested work."
    ),
    "SCOPED": (
        "Deliver the requested writing or writing guidance directly. Preserve the commissioned thesis "
        "as the author's argument. For its central recommendation, build the argument around a concrete "
        "situation where its reasoning applies and a materially different situation where the same "
        "recommendation would not follow. Let that difference change what the reader can actually choose. "
        "Integrate both into the requested genre. Use history for relevant author context, not as proof "
        "that a claim about others is true."
    ),
}


def applies(query):
    return bool(GENRE.search(query) and STANCE.search(query))


def actor_wire(original, arm):
    wire = deepcopy(original)
    if wire["messages"][0]["role"] != "system":
        raise ValueError("Expected the frozen Actor system message")
    wire["messages"][0]["content"] += "\n\n" + GUIDANCE[arm]
    return wire
