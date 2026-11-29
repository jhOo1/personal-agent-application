"""Choose full history before selection for requests tied to a recorded roster."""
import re

NAME = r"[A-Z][a-z]+"
NAMES = re.compile(rf"\b{NAME}(?:(?:,\s*(?:and\s+)?|\s+and\s+){NAME})+\b")
WORD = re.compile(r"[a-z]+")
STOP = set("a an and are as at be but by do for from has have help i in into is it me my of on or our some that the their them this to user wants we what with".split())


def bigrams(text):
    words = WORD.findall(text.lower())
    return {(a, b) for a, b in zip(words, words[1:]) if a not in STOP and b not in STOP}


def routes(query, memories):
    """Return broad and task-matched roster flags. Never reads grades, IDs or tracks."""
    query_pairs = bigrams(query)
    broad = False
    for i, memory in enumerate(memories):
        for match in NAMES.finditer(memory):
            names = re.findall(NAME, match.group())
            if len(set(names)) < 2:
                continue
            cross_reference = any(re.search(r"\b" + name + r"\b", other)
                                  for j, other in enumerate(memories) if j != i for name in names)
            if not cross_reference:
                continue
            broad = True
            description = memory[:match.start()] + " | " + memory[match.end():]
            if bigrams(description) & query_pairs:
                return True, True
    return broad, False
