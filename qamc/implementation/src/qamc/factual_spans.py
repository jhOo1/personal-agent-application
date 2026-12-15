"""Flag a revision that removes concrete details shared by the brief and original letter."""
from collections import Counter
import re
import unicodedata

TOKEN = re.compile(r"[\w.+-]+@[\w.-]+\.\w+|\d+(?:[.:]\d+)*|[^\W\d_]+(?:[-’'][^\W\d_]+)*",
                   flags=re.UNICODE)
NON_NAMES = frozenset("I My Our We He She They You Your His Her Their It The A An In On At This That".split())


def words(text):
    normalized = unicodedata.normalize("NFKC", text).replace("’", "'")
    normalized = re.sub(r"(?<=\d),(?=\d{3}\b)", "", normalized)
    return [m.group().removesuffix("'s") for m in TOKEN.finditer(normalized)]


def anchors(task, draft):
    """A name must be capitalized inside a fact or recur across the factual brief."""
    lines = [words(fact) for fact in task["facts"]]
    seen = Counter(w for line in lines for w in set(line))
    original = {w.casefold() for w in words(draft)}
    numbers, names = set(), set()
    for line in lines:
        for i, text in enumerate(line):
            token = text.casefold()
            if token not in original:
                continue
            if text[0].isdigit() or "@" in text:
                numbers.add(token)
            elif text[0].isupper() and text not in NON_NAMES and len(text) > 1 and (i or seen[text] > 1):
                names.add(token)
    return numbers, names


def removed(task, draft, edited):
    present = {w.casefold() for w in words(edited)}
    spans = anchors(task, draft)
    return tuple(len(group - present) for group in spans)


def deliver(task, draft, edited):
    return draft if any(removed(task, draft, edited)) else edited
