"""Reject an incomplete emphasis span ending immediately after an English title."""
import re

TITLE_END = re.compile(r"\b(?:Dr|Mr|Mrs|Ms|Prof|Rev|Capt|Lt|Col)\.$", re.I)


def reject_truncated_title(rendered):
    """Only for a renderer output with exactly one checked insertion pair."""
    match = re.search(r"\*\*([^*\n]+)\*\*(?=[ \t]+\S)", rendered)
    return bool(match and TITLE_END.search(match.group(1)))
