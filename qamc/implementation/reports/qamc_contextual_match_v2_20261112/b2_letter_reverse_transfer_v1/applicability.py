"""Prospective query-only routing for a requested message to another person or institution."""
import re

# A completed addressed artifact, distinct from advice on how to write or a reusable form.
DRAFT = re.compile(r"\b(?:write|draft|compose|prepare|craft|send|create|generate|drafting|writing|rewrit(?:e|ing))\b", re.I)
ARTIFACT = re.compile(r"\b(?:e-?mail|letter|message|memo|invitation|notice|correspondence|reply|appeal)\b", re.I)
INSTRUCTIONAL = re.compile(r"\b(?:template|examples? of|tips (?:on|for)|teach me|how (?:can|do|should) I write)\b", re.I)
CHINESE_DRAFT = re.compile(r"写|拟|起草|撰写|发")
CHINESE_ARTIFACT = re.compile(r"邮件|信函|短信|邀请函|通知书|申请书|一封信")


def is_correspondence(query):
    if INSTRUCTIONAL.search(query) or "模板" in query:
        return False
    for verb in DRAFT.finditer(query):
        if ARTIFACT.search(query[verb.end():verb.end()+100]):
            return True
    return any(CHINESE_ARTIFACT.search(query[verb.end():verb.end()+38]) for verb in CHINESE_DRAFT.finditer(query))
