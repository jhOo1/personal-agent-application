"""Propose the bounded path when a distinctive query string recurs in a source."""
import re

TERM = re.compile(r'“([^”\n]{2,80})”|"([^"\n]{2,80})"|(?<![\w-])([A-Z]{2,}[A-Z0-9]*|[A-Z][a-z]+(?: [A-Z][a-z]+)*)(?![\w-])')


def named_reference(query, sources):
    for m in TERM.finditer(query):
        phrase = next(group for group in m.groups() if group is not None)
        if m.group(3) and not phrase.isupper():
            before = query[:m.start()].rstrip()
            if not before or before[-1] in ".!?":
                continue
        pattern = re.compile(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", re.IGNORECASE)
        if any(pattern.search(source["text"]) for source in sources):
            return True
    return False
