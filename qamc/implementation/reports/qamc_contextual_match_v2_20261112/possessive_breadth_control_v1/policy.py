"""Frozen surface-cue competitor for the existing breadth decision."""
import re

POSSESSIVE = re.compile(r"\b(?:my|our)\b", re.IGNORECASE)


def endpoint(query, selected_count):
    if selected_count is None:
        return None
    return "FULL" if selected_count > 0 and POSSESSIVE.search(query) else "SELECTED"
