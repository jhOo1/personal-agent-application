"""Deterministic lookup inside one task's fixed original memory pool."""

from collections import Counter
from math import log1p
import re
from unicodedata import normalize


_SEGMENTS = re.compile(r"[\u3400-\u9fff]+|[a-z0-9]+")


def terms(text):
    words = Counter()
    for block in _SEGMENTS.findall(normalize("NFKC", text).casefold()):
        if ord(block[0]) >= 0x3400:
            words.update(block[i:i + 2] for i in range(len(block) - 1))
        else:
            words[block] += 1
    return words


def find(query, original, seen=()):
    """Return one untouched record (or nothing) without considering labels."""
    q = terms(query)
    if not q or not original:
        return None
    documents = [terms(row["text"]) for row in original]
    lengths = [sum(d.values()) for d in documents]
    average = sum(lengths) / len(documents)
    if not average:
        return None
    coverage = Counter(token for d in documents for token in d)
    idf = {token: log1p((len(documents) - coverage[token] + 0.5) / (coverage[token] + 0.5))
           for token in q if token in coverage}
    best, value = None, 0.0
    for item, document, length in zip(original, documents, lengths):
        if item["memory_id"] in seen:
            continue
        balance = 1.2 * (0.25 + 0.75 * length / average)
        relevance = sum(idf[t] * (2.2 * document[t]) / (document[t] + balance)
                        for t in idf if t in document)
        if relevance > value:
            best, value = item, relevance
    return best
