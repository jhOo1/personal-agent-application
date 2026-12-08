"""Omit a known manual when its tools are absent from the writer request."""

from hashlib import sha256


_TOOL_SECTION = "96daee0902c5b7bbdc0b8a3dbab8a5156fd6d80d3f3f90c2cb4a435089b1723f"
_START = "\n# Tools\n"
_STOP = "\n# Closing Instructions\n"


def remove_unmounted_manual(wire):
    messages = wire["messages"]
    if ("tools" in wire or "functions" in wire or "tool_choice" in wire
            or len(messages) != 2 or messages[0]["role"] != "system" or messages[1]["role"] != "user"):
        return wire
    system = messages[0]["content"]
    if system.count(_START) != 1 or system.count(_STOP) != 1:
        return wire
    start, stop = system.index(_START), system.index(_STOP)
    if stop <= start or sha256(system[start:stop].encode()).hexdigest() != _TOOL_SECTION:
        return wire
    return {**wire, "messages": [{**messages[0], "content": system[:start] + system[stop:]}, messages[1]]}
