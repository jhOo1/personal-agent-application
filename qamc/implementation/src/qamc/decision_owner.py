"""A narrow English control for reopening a decision about the requester's own subject."""
import re

POSSESSIVE = re.compile(r"\b(?:my|our)\b", re.IGNORECASE)


def candidates(view):
    query = view["assignment"]["query"]
    return {d["index"] for d in view["decisions"] if d["kind"] == "personal"
            and d["anchor"] in query and POSSESSIVE.search(d["anchor"])}


def allowed(view, additions):
    """Authorize the proposed bundle together, including every proposed destination."""
    owned = candidates(view)
    return bool(additions) and all(index in owned for index, _ in additions.values())
