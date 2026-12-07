"""Check which visible factual records still have a lexical witness."""
import re

def phrases(text):
    words = re.findall(r"[^\W_]+", text.casefold())
    return set(zip(words, words[1:], words[2:], words[3:]))

def preserves(first, second, facts):
    before, after = phrases(first), phrases(second)
    for record in facts:
        if record.startswith(("#", "Inferred from past conversations", "about the user -")):
            continue
        if re.search(r"\bprefer(?:s)?\b", record, re.I):
            continue
        evidence = phrases(record)
        if evidence & before and not evidence & after:
            return False
    return True
