"""Return the writer path given the existing compiler output and visible sources."""
import re

BREVITY = re.compile(r"""(?:i|[\w'-]+) prefers? (?:short, simple|concise) responses\.""", re.I)


def writer_path(compiled_request, source_texts):
    if compiled_request is None:
        return "gate"
    if any(BREVITY.fullmatch(" ".join(text.split())) for text in source_texts):
        return "gate"
    return "compiled"
