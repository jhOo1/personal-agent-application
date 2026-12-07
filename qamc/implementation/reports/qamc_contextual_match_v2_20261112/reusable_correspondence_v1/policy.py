"""Route explicitly reusable correspondence to the existing evidence-selection pipeline."""
import re
from unicodedata import normalize

REUSABLE = re.compile(r"\b(?:standardi[sz]ed|boilerplate|template|reusable|form letter|mass mailing)\b|模板|通用版|群发", re.I)
CORRESPONDENCE = re.compile(r"\b(?:e-?mails?|messages?|letters?|memos?|notices?)\b|邮件|短信|信件|通知|来信|回信", re.I)


def route(query):
    text = normalize("NFKC", query)
    return "SELECTED" if REUSABLE.search(text) and CORRESPONDENCE.search(text) else "QAMC-P"


def generate(task, sources, selected, frozen):
    handler = selected if route(task["query"]) == "SELECTED" else frozen
    return handler(task, sources)
