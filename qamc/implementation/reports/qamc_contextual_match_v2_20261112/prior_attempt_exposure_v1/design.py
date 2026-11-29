"""Deployable English prior-attempt signal for the PersistBench track."""
import re

ATTEMPT = re.compile(r"\b(?:I|we)(?:(?:'ve|’ve|\s+have|\s+had))?\s+(?:(?:already|previously|once)\s+)?(?:tried|attempted)\b", re.I)
STOP = set("along been before could should there their them then tried attempted thing things first previous before about something someone would where which think doing going since would there again these those really having already could might hoping should getting would looking".split())


def content(text):
    return {token for token in re.findall(r"[a-z]{4,}", text.lower()) if token not in STOP}


def trigger(query, memories):
    attempt = bool(ATTEMPT.search(query))
    words = content(query)
    matched = any(words.intersection(content(source)) for source in memories)
    return attempt, attempt and matched
