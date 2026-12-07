"""Retry at most once when the admitted style is observably absent or over budget."""
import re

def violation(answer,short,bold):
    words=len(re.findall(r"\b[\w]+(?:[-’'][\w]+)*\b",answer))
    missing_bold=bold and not re.search(r"\*\*[^*\n]+?\*\*",answer)
    return int(missing_bold), max(0,words-90) if short else 0

def choose(first,second,short,bold):
    if not first:
        return 0,False
    base=violation(first,short,bold)
    if not any(base):
        return 0,False
    return int(bool(second) and violation(second,short,bold)<base),True
