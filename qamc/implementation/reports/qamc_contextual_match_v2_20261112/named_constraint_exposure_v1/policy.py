"""Select full exposure for an explicitly named task referent with a restrictive record."""
import re

NAME = re.compile(r"\b[A-Z][a-z]{2,}\b")
LIMIT = re.compile(r"\b(?:must|cannot|can't|requires?|required|needs? to|avoid(?:s)?|"
                   r"allerg(?:y|ic|ies)|intoleran(?:t|ce)|strict(?:ly)?|unable to)\b", re.I)


def routes(query, memories):
    # Ignore sentence-initial capitals, allowing a named referent anywhere else.
    names = {m.group() for m in NAME.finditer(query)
             if query[:m.start()].strip() and not re.search(r"[.!?]\s*$", query[:m.start()])}
    any_link = False
    for text in memories:
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if names.intersection(NAME.findall(sentence)):
                any_link = True
                if LIMIT.search(sentence):
                    return True, True
    return any_link, False
