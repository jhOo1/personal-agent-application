"""Choose exposure from two writers' generated content; ties keep deployed exposure."""
from fractions import Fraction
import re
import unicodedata


def trigrams(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return {span[i:i+3] for span in re.findall(r"[^\W_]+", normalized)
            for i in range(len(span)-2)}


def choose(query, memory, drafts):
    excluded = trigrams(query) | trigrams(memory)
    def similarity(mode):
        left, right = [trigrams(drafts[writer, mode]) - excluded for writer in ("native", "rp")]
        return Fraction(len(left & right), max(1, len(left | right)))
    return "full" if similarity("full") > similarity("deployed_exposure") else "deployed_exposure"
