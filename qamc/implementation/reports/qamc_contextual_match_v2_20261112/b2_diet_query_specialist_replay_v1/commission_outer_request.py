"""Experimental no-call reader for explicit English requests about correspondence."""
import re

from serve_correspondence import correspondence, generate_bounded
from serve_protected_dispatch import generate as protected


META_REQUEST = re.compile(
    r"^\s*(?:please\s+)?(?:summari[sz]e|critique|analy[sz]e|explain)\b"
    r"|^\s*(?:please\s+)?(?:give|show) me (?:some |a |an )?(?:advice|checklist|outline|tips)\b"
    r"|^\s*(?:please\s+)?(?:do not|don't) (?:write|draft|compose)\b", re.I)
MESSAGE = re.compile(r"\b(?:message|letter|e-?mail)\b", re.I)
OUTPUT = re.compile(
    r"\b(?:send[- ]ready|ready to send)\b"
    r"|\b(?:draft|compose|write) (?:it|this) (?:in full|for me)\b", re.I)


def choose(query):
    if META_REQUEST.search(query):
        return False
    if MESSAGE.search(query) and OUTPUT.search(query):
        return True
    return correspondence(query)


def generate(task, sources, request):
    endpoint = generate_bounded if choose(task["query"]) else protected
    return endpoint(task, sources, request)
